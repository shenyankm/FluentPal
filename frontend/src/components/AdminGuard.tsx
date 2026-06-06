"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { ShieldAlert } from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useCurrentUser } from "@/hooks/use-current-user";
import { useI18n } from "@/i18n";

export function AdminGuard({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { t } = useI18n();
  const { user, loading } = useCurrentUser();

  useEffect(() => {
    if (!loading && user === null) {
      router.replace("/auth/login");
    }
  }, [loading, router, user]);

  if (loading || user === null) {
    return (
      <main className="grid min-h-screen place-items-center bg-background p-4">
        <Card className="w-full max-w-md rounded-lg">
          <CardHeader>
            <CardTitle>{t("admin.access.checkingTitle")}</CardTitle>
            <CardDescription>{t("admin.access.checkingDescription")}</CardDescription>
          </CardHeader>
        </Card>
      </main>
    );
  }

  if (user.role !== "admin") {
    return (
      <main className="grid min-h-screen place-items-center bg-background p-4">
        <Card className="w-full max-w-md rounded-lg">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert />
              {t("admin.access.forbiddenTitle")}
            </CardTitle>
            <CardDescription>{t("admin.access.forbiddenDescription")}</CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            {t("admin.access.forbiddenDetail")}
          </CardContent>
        </Card>
      </main>
    );
  }

  return children;
}
