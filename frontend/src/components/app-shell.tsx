"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { CSSProperties, ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import {
  Activity,
  Bell,
  BookOpen,
  ClipboardList,
  Flame,
  History,
  LayoutDashboard,
  Mic,
  Search,
  Settings,
  Shield,
  Sparkles,
  Sun,
} from "lucide-react";

import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Particles } from "@/components/ui/particles";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { useIsMobile } from "@/hooks/use-mobile";
import { useI18n, type TranslationKey } from "@/i18n";
import { getLearningPath, history, sessionReport } from "@/lib/api";
import { useCurrentUser } from "@/lib/use-current-user";
import { cn } from "@/lib/utils";
import type { LearningPathResponse, PracticeSession, Report } from "@/types/api";

const nav = [
  { href: "/dashboard", labelKey: "appShell.nav.dashboard", icon: LayoutDashboard },
  { href: "/scenarios", labelKey: "appShell.nav.scenarios", icon: Sparkles },
  { href: "/practice/new", labelKey: "appShell.nav.practice", icon: Mic },
  { href: "/history", labelKey: "appShell.nav.history", icon: History },
  { href: "/mistakes", labelKey: "appShell.nav.mistakes", icon: ClipboardList },
  { href: "/vocabulary", labelKey: "appShell.nav.phrases", icon: BookOpen },
  { href: "/pronunciation", labelKey: "appShell.nav.pronunciation", icon: Activity },
  { href: "/admin", labelKey: "appShell.nav.admin", icon: Shield },
  { href: "/settings", labelKey: "appShell.nav.settings", icon: Settings },
] satisfies Array<{ href: string; labelKey: TranslationKey; icon: LucideIcon }>;

function isActivePath(pathname: string, href: string) {
  if (href === "/dashboard") {
    return pathname === href;
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

function deriveInitials(displayName: string | undefined, email: string | undefined): string {
  const source = displayName?.trim() || email?.split("@")[0] || "";
  if (!source) {
    return "—";
  }
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length === 0) {
    return source.slice(0, 2).toUpperCase();
  }
  return parts
    .slice(0, 2)
    .map((part) => part[0] ?? "")
    .join("")
    .toUpperCase();
}

const PUBLIC_PATH_PREFIXES = ["/auth/", "/onboarding"];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isMobile = useIsMobile();
  const { t } = useI18n();
  const auth = useCurrentUser();
  const [sessions, setSessions] = useState<PracticeSession[]>([]);
  const [latestReport, setLatestReport] = useState<Report | null>(null);
  const [learningPath, setLearningPath] = useState<LearningPathResponse | null>(null);

  useEffect(() => {
    if (auth.status !== "ready") {
      return;
    }
    history().then(setSessions).catch(() => setSessions([]));
    getLearningPath()
      .then(setLearningPath)
      .catch(() => setLearningPath({ learning_paths: [], review_tasks: [], daily_tasks: [] }));
  }, [auth.status]);

  useEffect(() => {
    const ended = sessions.find((session) => session.status === "ended");
    if (!ended) {
      setLatestReport(null);
      return;
    }
    let cancelled = false;
    sessionReport(ended.id)
      .then((report) => {
        if (!cancelled) {
          setLatestReport(report);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setLatestReport(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [sessions]);

  useEffect(() => {
    if (auth.status !== "unauthenticated") {
      return;
    }
    if (pathname === "/") {
      return;
    }
    if (PUBLIC_PATH_PREFIXES.some((prefix) => pathname.startsWith(prefix))) {
      return;
    }
    router.replace("/auth/login");
  }, [auth.status, pathname, router]);

  const sidebarScore = latestReport ? String(latestReport.overall_score) : t("appShell.score.empty");
  const sidebarCefr = latestReport?.cefr_estimate ?? "—";
  const activePath = learningPath?.learning_paths[0];
  const pathTotal = activePath?.plan.length ?? 0;
  const pathProgress = activePath && pathTotal ? Math.round((activePath.current_step / pathTotal) * 100) : 0;
  const displayName = auth.status === "ready" ? auth.user.display_name : "";
  const email = auth.status === "ready" ? auth.user.email : "";
  const initials = deriveInitials(displayName, email);

  return (
    <SidebarProvider
      style={
        {
          "--sidebar-width": "17rem",
          "--sidebar-width-icon": "4.5rem",
        } as CSSProperties
      }
    >
      <Sidebar collapsible="icon" className="border-sidebar-border bg-sidebar text-sidebar-foreground">
        <SidebarHeader className="gap-4 p-4">
          <Link href="/" className="flex min-w-0 items-center gap-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-lg border border-cyan-300/45 bg-cyan-300/10 text-cyan-200">
              <Mic />
            </span>
            <span className="truncate text-xl font-semibold">FluentPal</span>
          </Link>
          {activePath ? (
            <div className="hidden rounded-lg border border-sidebar-border bg-sidebar-accent/55 p-3 group-data-[collapsible=icon]:hidden md:block">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-sidebar-foreground/70">{activePath.title}</span>
                <Activity className="text-cyan-200" />
              </div>
              <div className="mt-4 flex items-center gap-4">
                <div className="grid size-20 place-items-center rounded-full border-4 border-cyan-300/70 text-3xl font-semibold text-cyan-200 shadow-[0_0_28px_rgba(34,211,238,0.35)]">
                  {sidebarScore}
                </div>
                <div className="flex flex-col gap-1">
                  <span className="text-xs text-sidebar-foreground/65">{t("appShell.cefr")}</span>
                  <span className="text-2xl font-semibold text-cyan-200">{sidebarCefr}</span>
                </div>
              </div>
              <Progress value={pathProgress} className="mt-4" />
            </div>
          ) : null}
        </SidebarHeader>
        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupContent>
              <SidebarMenu>
                {nav.map((item) => {
                  const Icon = item.icon;
                  const label = t(item.labelKey);
                  return (
                    <SidebarMenuItem key={item.href}>
                      <SidebarMenuButton
                        tooltip={label}
                        isActive={isActivePath(pathname, item.href)}
                        render={<Link href={item.href} />}
                        className="h-10 data-active:bg-cyan-300/12 data-active:text-cyan-100 data-active:ring-1 data-active:ring-cyan-300/25"
                      >
                        <Icon />
                        <span>{label}</span>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  );
                })}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>
        <SidebarFooter className="gap-3 p-4">
          <div className="hidden rounded-lg border border-sidebar-border bg-sidebar-accent/50 p-3 group-data-[collapsible=icon]:hidden md:block">
            <div className="flex items-center gap-2 text-cyan-100">
              <Flame />
              <span className="text-lg font-semibold">—</span>
              <span className="text-xs text-sidebar-foreground/65">{t("appShell.dayStreak.empty")}</span>
            </div>
          </div>
          <Separator className="bg-sidebar-border" />
          <div className="flex items-center gap-3 group-data-[collapsible=icon]:justify-center">
            <span className="grid size-9 place-items-center rounded-full bg-sidebar-accent text-sm font-semibold">{initials}</span>
            <div className="min-w-0 group-data-[collapsible=icon]:hidden">
              <p className="truncate text-sm font-medium">{displayName || t("appShell.signInPrompt")}</p>
              <p className="truncate text-xs text-sidebar-foreground/60">{email || "—"}</p>
            </div>
          </div>
        </SidebarFooter>
      </Sidebar>
      <SidebarInset className="relative min-w-0 overflow-hidden bg-background">
        <Particles className="absolute inset-x-0 top-0 h-44 opacity-45 md:opacity-70" quantity={isMobile ? 18 : 42} staticity={70} color="#22d3ee" />
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b bg-background/88 px-4 backdrop-blur-md">
          <SidebarTrigger />
          <div className="relative hidden w-full max-w-sm md:block">
            <Search className="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <Input className="h-9 bg-card pl-8" placeholder={t("appShell.searchPlaceholder")} />
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Badge variant="secondary" className="hidden md:inline-flex">
              <Flame data-icon="inline-start" />
              {t("appShell.dayStreak.empty")}
            </Badge>
            <LanguageSwitcher compact />
            <Button variant="ghost" size="icon" aria-label={t("common.notifications")}>
              <Bell />
            </Button>
            <Button variant="ghost" size="icon" aria-label={t("common.theme")}>
              <Sun />
            </Button>
          </div>
        </header>
        <main className="relative z-10 mx-auto flex w-full max-w-[1500px] flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      </SidebarInset>
    </SidebarProvider>
  );
}

export function PageHeader({
  title,
  titleKey,
  description,
  descriptionKey,
  action,
  className,
  showLiveBadge,
}: {
  title?: string;
  titleKey?: TranslationKey;
  description?: string;
  descriptionKey?: TranslationKey;
  action?: ReactNode;
  className?: string;
  showLiveBadge?: boolean;
}) {
  const { t } = useI18n();
  const resolvedTitle = titleKey ? t(titleKey) : (title ?? "");
  const resolvedDescription = descriptionKey ? t(descriptionKey) : (description ?? "");
  const shouldShowLiveBadge = showLiveBadge ?? title?.toLowerCase().includes("practice") ?? false;

  return (
    <header className={cn("flex flex-col gap-4 md:flex-row md:items-end md:justify-between", className)}>
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-normal text-foreground md:text-3xl">{resolvedTitle}</h1>
          {shouldShowLiveBadge ? <Badge>{t("common.live")}</Badge> : null}
        </div>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground">{resolvedDescription}</p>
      </div>
      {action}
    </header>
  );
}
