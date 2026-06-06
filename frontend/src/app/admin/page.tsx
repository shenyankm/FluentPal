"use client";

import Link from "next/link";
import { Activity, Bot, Database, HeartPulse, Settings, Shield, Users } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n, type TranslationKey } from "@/i18n";

const adminLinks = [
  { href: "/admin/scenarios", labelKey: "admin.links.scenarios", icon: Database },
  { href: "/admin/prompts", labelKey: "admin.links.prompts", icon: Bot },
  { href: "/admin/users", labelKey: "admin.links.users", icon: Users },
  { href: "/admin/settings", labelKey: "admin.links.settings", icon: Settings },
] satisfies Array<{ href: string; labelKey: TranslationKey; icon: typeof Database }>;

export default function AdminPage() {
  const { t } = useI18n();

  return (
    <AppShell>
      <PageHeader titleKey="admin.overview.title" descriptionKey="admin.overview.description" />
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard
          label={t("admin.metrics.scenarios.label")}
          value="3"
          detail={t("admin.metrics.scenarios.detail")}
          icon={Database}
          animated
        />
        <MetricCard
          label={t("admin.metrics.prompts.label")}
          value="3"
          detail={t("admin.metrics.prompts.detail")}
          icon={Bot}
          accent="accent"
          animated
        />
        <MetricCard
          label={t("admin.metrics.models.label")}
          value="3"
          detail={t("admin.metrics.models.detail")}
          icon={Activity}
          accent="neutral"
          animated
        />
        <MetricCard
          label={t("admin.metrics.health.label")}
          value="OK"
          detail={t("admin.metrics.health.detail")}
          icon={HeartPulse}
          accent="correction"
        />
      </div>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("admin.workbench.title")}</CardTitle>
          <CardDescription>{t("admin.workbench.description")}</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-4">
          {adminLinks.map((item) => {
            const Icon = item.icon;
            return (
              <Button
                key={item.href}
                variant="outline"
                className="h-auto justify-start p-3"
                nativeButton={false}
                render={<Link href={item.href} />}
              >
                <Icon data-icon="inline-start" />
                {t(item.labelKey)}
                <Badge variant="secondary" className="ml-auto">
                  {t("common.open")}
                </Badge>
              </Button>
            );
          })}
          <Button
            variant="outline"
            className="h-auto justify-start p-3"
            nativeButton={false}
            render={<Link href="/admin/analytics" />}
          >
            <Shield data-icon="inline-start" />
            {t("admin.links.analytics")}
            <Badge variant="secondary" className="ml-auto">
              {t("common.open")}
            </Badge>
          </Button>
        </CardContent>
      </Card>
    </AppShell>
  );
}
