"use client";

import Link from "next/link";

import { AuthForm } from "@/components/AuthForm";
import { PageHeader } from "@/components/app-shell";
import { buttonVariants } from "@/components/ui/button";
import { useI18n } from "@/i18n";
import { cn } from "@/lib/utils";

export default function LoginPage() {
  const { t } = useI18n();

  return (
    <main className="min-h-screen bg-background px-4 py-12">
      <PageHeader titleKey="auth.signIn" descriptionKey="auth.signInDescription" />
      <AuthForm mode="login" />
      <p className="mt-5 text-center text-sm text-muted-foreground">
        {t("auth.noAccount")}{" "}
        <Link className={cn(buttonVariants({ variant: "link" }), "px-0")} href="/auth/register">
          {t("auth.createOne")}
        </Link>
      </p>
    </main>
  );
}
