import Link from "next/link";

import { AuthForm } from "@/components/AuthForm";
import { PageHeader } from "@/components/app-shell";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export default function LoginPage() {
  return (
    <main className="min-h-screen bg-background px-4 py-12">
      <PageHeader title="Sign in" description="Use the demo account or your own account to enter the practice workspace." />
      <AuthForm mode="login" />
      <p className="mt-5 text-center text-sm text-muted-foreground">
        No account?{" "}
        <Link className={cn(buttonVariants({ variant: "link" }), "px-0")} href="/auth/register">
          Create one
        </Link>
      </p>
    </main>
  );
}
