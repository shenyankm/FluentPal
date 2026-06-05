import { AuthForm } from "@/components/AuthForm";
import { PageHeader } from "@/components/app-shell";

export default function RegisterPage() {
  return (
    <main className="min-h-screen bg-background px-4 py-12">
      <PageHeader title="Create account" description="Create a learner profile before choosing your speaking path." />
      <AuthForm mode="register" />
    </main>
  );
}
