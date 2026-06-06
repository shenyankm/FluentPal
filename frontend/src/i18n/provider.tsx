"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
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

const fallbackContext: I18nContextValue = {
  locale: defaultLocale,
  setLocale: () => undefined,
  t: (key, values) => formatMessage(messages[defaultLocale][key] ?? key, values),
};

const I18nContext = createContext<I18nContextValue>(fallbackContext);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(defaultLocale);

  useEffect(() => {
    setLocaleState(detectLocale());
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
    writeStoredLocale(locale);
  }, [locale]);

  const setLocale = useCallback((nextLocale: Locale) => {
    setLocaleState(nextLocale);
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
