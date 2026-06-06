"use client";

import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Bot, CheckCircle2, Mic, Sparkles, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Particles } from "@/components/ui/particles";
import { ShimmerButton } from "@/components/ui/shimmer-button";
import { SparklesText } from "@/components/ui/sparkles-text";
import { useIsMobile } from "@/hooks/use-mobile";
import { useI18n } from "@/i18n";
import { cn } from "@/lib/utils";

export default function HomePage() {
  const router = useRouter();
  const isMobile = useIsMobile();
  const { t } = useI18n();
  const features = [
    { icon: Mic, title: t("home.feature.realtime.title"), text: t("home.feature.realtime.text") },
    {
      icon: Sparkles,
      title: t("home.feature.structured.title"),
      text: t("home.feature.structured.text"),
    },
    {
      icon: TrendingUp,
      title: t("home.feature.learning.title"),
      text: t("home.feature.learning.text"),
    },
  ];

  return (
    <main className="relative min-h-screen overflow-hidden bg-background">
      <Particles
        className="absolute inset-x-0 top-0 h-[520px] opacity-60 md:opacity-70"
        quantity={isMobile ? 24 : 64}
        staticity={70}
        color="#22d3ee"
      />
      <section className="relative mx-auto grid min-h-[86vh] max-w-7xl items-center gap-10 px-6 py-10 lg:grid-cols-[1fr_1.08fr]">
        <div className="flex flex-col items-start gap-7">
          <div className="flex items-center gap-3">
            <span className="grid size-11 place-items-center rounded-lg bg-sidebar text-cyan-200 shadow-[0_0_32px_rgba(34,211,238,0.35)]">
              <Mic />
            </span>
            <SparklesText
              className="text-4xl font-semibold tracking-normal text-foreground"
              sparklesCount={8}
            >
              FluentPal
            </SparklesText>
          </div>
          <h1 className="max-w-3xl text-5xl font-semibold leading-tight tracking-normal text-foreground md:text-7xl">
            {t("home.hero.title")}
          </h1>
          <p className="max-w-2xl text-xl leading-8 text-muted-foreground">
            {t("home.hero.description")}
          </p>
          <div className="flex flex-wrap gap-3">
            <ShimmerButton
              onClick={() => router.push("/auth/login")}
              background="linear-gradient(135deg, #0f766e 0%, #102033 100%)"
              shimmerColor="#67e8f9"
            >
              {t("home.startDemo")}
              <ArrowRight className="ml-2" />
            </ShimmerButton>
            <Link
              href="/scenarios"
              className={cn(buttonVariants({ variant: "outline", size: "lg" }), "bg-card")}
            >
              {t("home.browseScenarios")}
            </Link>
          </div>
        </div>
        <Card className="relative rounded-lg bg-card/95 shadow-[0_24px_80px_rgba(16,32,51,0.14)]">
          <BorderBeam size={190} duration={12} colorFrom="#22d3ee" colorTo="#0f766e" />
          <CardHeader>
            <div className="flex items-center justify-between gap-3">
              <div>
                <CardTitle>{t("home.preview.title")}</CardTitle>
                <CardDescription>{t("home.preview.description")}</CardDescription>
              </div>
              <Badge>{t("common.live")}</Badge>
            </div>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <div className="rounded-lg border bg-muted/40 p-3">
              <div className="flex items-center gap-3">
                <span className="grid size-9 place-items-center rounded-full bg-primary text-primary-foreground">
                  <Bot />
                </span>
                <p>Tell me about a time you solved a difficult problem.</p>
              </div>
            </div>
            <div className="ml-auto max-w-[88%] rounded-lg border border-accent/30 bg-accent/25 p-3">
              {t("home.preview.userLabel")}: I want improve how I explain my project.
            </div>
            <div className="rounded-lg border border-correction/25 bg-correction/10 p-3">
              <div className="flex items-center gap-2 text-correction">
                <CheckCircle2 />
                <span className="font-medium">{t("home.preview.correctionCard")}</span>
              </div>
              <p className="mt-2">I want to improve how I explain my project.</p>
            </div>
          </CardContent>
        </Card>
      </section>
      <section className="relative mx-auto grid max-w-7xl gap-4 px-6 pb-12 md:grid-cols-3">
        {features.map((feature) => {
          const Icon = feature.icon;
          return (
            <Card key={feature.title} className="rounded-lg">
              <CardHeader>
                <div className="grid size-10 place-items-center rounded-lg bg-primary/10 text-primary">
                  <Icon />
                </div>
                <CardTitle>{feature.title}</CardTitle>
                <CardDescription>{feature.text}</CardDescription>
              </CardHeader>
            </Card>
          );
        })}
      </section>
    </main>
  );
}
