"use client";

import { Globe2 } from "lucide-react";

import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { isLocale, supportedLocales } from "@/i18n/config";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

export function LanguageSwitcher({
  className,
  compact = false,
}: {
  className?: string;
  compact?: boolean;
}) {
  const { locale, setLocale, t } = useI18n();

  return (
    <Select
      value={locale}
      onValueChange={(value) => {
        if (isLocale(value)) {
          setLocale(value);
        }
      }}
    >
      <SelectTrigger
        aria-label={t("common.selectLanguage")}
        className={cn(compact ? "w-[120px]" : "w-[168px]", "bg-card", className)}
      >
        <Globe2 />
        <SelectValue />
      </SelectTrigger>
      <SelectContent align="end" alignItemWithTrigger={false}>
        <SelectGroup>
          {supportedLocales.map((item) => (
            <SelectItem key={item} value={item}>
              {item === "en-US" ? t("common.english") : t("common.chinese")}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );
}
