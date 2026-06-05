import { AuthForm } from "@/components/AuthForm";
import { PageHeader } from "@/components/app-shell";

export default function RegisterPage() {
  return (
    <main className="min-h-screen bg-background px-4 py-12">
      <PageHeader titleKey="auth.createAccount" descriptionKey="auth.createAccountDescription" />
      <AuthForm mode="register" />
    </main>
  );
}
