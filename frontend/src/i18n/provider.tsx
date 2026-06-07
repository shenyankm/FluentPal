"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import { defaultLocale, isLocale, localeStorageKey, type Locale } from "@/i18n/config";
import { messages, type TranslationKey } from "@/i18n/messages";

type TranslationValues = Record<string, string | number>;

type I18nContextValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: (key: TranslationKey, values?: TranslationValues) => string;
};

function formatMessage(template: string, values?: TranslationValues) {
  if (!values) {
    return template;
  }
  return template.replace(/\{(\w+)\}/g, (match, key) => String(values[key] ?? match));
}

function readStoredLocale(): Locale | null {
  try {
    const stored = window.localStorage.getItem(localeStorageKey);
    return isLocale(stored) ? stored : null;
  } catch {
    return null;
  }
}

function writeStoredLocale(locale: Locale) {
  try {
    window.localStorage.setItem(localeStorageKey, locale);
  } catch {
    // Storage can be disabled in private or locked-down browser contexts.
  }
}

function detectLocale(): Locale {
  if (typeof window === "undefined") {
    return defaultLocale;
  }

  const stored = readStoredLocale();
  if (stored) {
    return stored;
  }

  const languages =
    window.navigator.languages.length > 0
      ? window.navigator.languages
      : [window.navigator.language];
  const prefersChinese = languages.some((language) => language.toLowerCase().startsWith("zh"));
  return prefersChinese ? "zh-CN" : defaultLocale;
}

// External store backing the active locale.
//
// Why useSyncExternalStore instead of useState + useEffect: the SSR HTML and the
// FIRST client render must agree or React reports a hydration mismatch. A
// `useState(defaultLocale)` + `useEffect(detectLocale)` approach flips the
// locale in an effect. That is safe for the synchronously-hydrated tree, but
// `/practice/new` renders translated content inside a `<Suspense>` boundary that
// hydrates independently and can finish AFTER the provider effect has already
// switched the locale to the persisted `zh-CN` — so the suspended subtree
// hydrates against server HTML that still says `en-US` and mismatches.
//
// useSyncExternalStore solves this structurally: React uses `getServerSnapshot`
// (always the default locale) for SSR *and* for the entire hydration pass,
// including late-resolving Suspense boundaries, then swaps to `getSnapshot`
// (the persisted/detected locale) only once hydration is complete. The brief
// default-locale flash before the swap is the accepted trade-off.
const localeStore = (() => {
  let current: Locale = defaultLocale;
  // True once the user explicitly picks a locale this session, so we preserve
  // their choice across remounts instead of re-running detection over it.
  let userSelected = false;
  const listeners = new Set<() => void>();

  function emit() {
    for (const listener of listeners) {
      listener();
    }
  }

  return {
    subscribe(listener: () => void) {
      // On the first subscriber of a fresh mount (and only when the user has not
      // explicitly chosen a locale), resolve the persisted/detected locale, then
      // notify so React re-renders once hydration has finished.
      if (listeners.size === 0 && !userSelected) {
        const detected = detectLocale();
        if (detected !== current) {
          current = detected;
          // Defer the notification so it lands after the initial commit.
          queueMicrotask(emit);
        }
      }
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
        // When the whole tree unmounts, drop the in-memory selection so a fresh
        // mount re-detects from storage — mirroring a real page reload, where
        // this module re-initializes from scratch. Persistence still lives in
        // localStorage, so the user's choice is not lost.
        if (listeners.size === 0) {
          userSelected = false;
        }
      };
    },
    getSnapshot(): Locale {
      return current;
    },
    getServerSnapshot(): Locale {
      return defaultLocale;
    },
    set(next: Locale) {
      userSelected = true;
      if (next === current) {
        return;
      }
      current = next;
      emit();
    },
  };
})();

const fallbackContext: I18nContextValue = {
  locale: defaultLocale,
  setLocale: () => undefined,
  t: (key, values) => formatMessage(messages[defaultLocale][key] ?? key, values),
};

const I18nContext = createContext<I18nContextValue>(fallbackContext);

export function I18nProvider({ children }: { children: ReactNode }) {
  const locale = useSyncExternalStore(
    localeStore.subscribe,
    localeStore.getSnapshot,
    localeStore.getServerSnapshot,
  );

  useEffect(() => {
    document.documentElement.lang = locale;
    writeStoredLocale(locale);
  }, [locale]);

  const setLocale = useCallback((nextLocale: Locale) => {
    localeStore.set(nextLocale);
  }, []);

  const t = useCallback(
    (key: TranslationKey, values?: TranslationValues) => {
      const template = messages[locale][key] ?? messages[defaultLocale][key] ?? key;
      return formatMessage(template, values);
    },
    [locale],
  );

  const value = useMemo(() => ({ locale, setLocale, t }), [locale, setLocale, t]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}
