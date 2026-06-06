"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, LogIn, UserPlus } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/i18n";
import { login, register } from "@/lib/api";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const { t } = useI18n();
  const [email, setEmail] = useState(mode === "login" ? "demo@example.com" : "");
  const [password, setPassword] = useState(mode === "login" ? "DemoPassword123!" : "");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, password, displayName || email.split("@")[0]);
      }
      router.push(mode === "register" ? "/onboarding" : "/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : t("auth.unknownFailure"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="mx-auto max-w-md rounded-lg">
      <CardHeader>
        <CardTitle>
          {mode === "login" ? t("auth.welcomeBack") : t("auth.createAccountTitle")}
        </CardTitle>
        <CardDescription>
          {mode === "login" ? t("auth.loginDescription") : t("auth.registerDescription")}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={submit}>
          <FieldGroup>
            {mode === "register" ? (
              <Field>
                <FieldLabel htmlFor="display-name">{t("auth.displayName")}</FieldLabel>
                <Input
                  id="display-name"
                  value={displayName}
                  onChange={(event) => setDisplayName(event.target.value)}
                />
              </Field>
            ) : null}
            <Field data-invalid={Boolean(error)}>
              <FieldLabel htmlFor="email">{t("auth.email")}</FieldLabel>
              <Input
                id="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                type="email"
                required
                aria-invalid={Boolean(error)}
              />
            </Field>
            <Field data-invalid={Boolean(error)}>
              <FieldLabel htmlFor="password">{t("auth.password")}</FieldLabel>
              <Input
                id="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type="password"
                required
                aria-invalid={Boolean(error)}
              />
              {error ? <FieldError>{error}</FieldError> : null}
            </Field>
            {error ? (
              <Alert variant="destructive">
                <AlertCircle />
                <AlertTitle>{t("auth.authFailed")}</AlertTitle>
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            ) : null}
            <Button type="submit" disabled={loading} className="w-full" size="lg">
              {mode === "login" ? (
                <LogIn data-icon="inline-start" />
              ) : (
                <UserPlus data-icon="inline-start" />
              )}
              {loading
                ? t("auth.working")
                : mode === "login"
                  ? t("auth.signIn")
                  : t("auth.createAccount")}
            </Button>
          </FieldGroup>
        </form>
      </CardContent>
    </Card>
  );
}
