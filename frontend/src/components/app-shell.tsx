"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { CSSProperties, ReactNode } from "react";
import {
  Activity,
  Bell,
  BookOpen,
  ClipboardList,
  Flame,
  Globe2,
  History,
  LayoutDashboard,
  Mic,
  Search,
  Settings,
  Shield,
  Sparkles,
  Sun,
} from "lucide-react";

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
import { cn } from "@/lib/utils";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/scenarios", label: "Scenarios", icon: Sparkles },
  { href: "/practice/new", label: "Practice", icon: Mic },
  { href: "/history", label: "History", icon: History },
  { href: "/mistakes", label: "Mistakes", icon: ClipboardList },
  { href: "/vocabulary", label: "Phrases", icon: BookOpen },
  { href: "/pronunciation", label: "Pronunciation", icon: Activity },
  { href: "/admin", label: "Admin", icon: Shield },
  { href: "/settings", label: "Settings", icon: Settings },
];

function isActivePath(pathname: string, href: string) {
  if (href === "/dashboard") {
    return pathname === href;
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const isMobile = useIsMobile();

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
          <div className="hidden rounded-lg border border-sidebar-border bg-sidebar-accent/55 p-3 group-data-[collapsible=icon]:hidden md:block">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-sidebar-foreground/70">Interview Confidence</span>
              <Activity className="text-cyan-200" />
            </div>
            <div className="mt-4 flex items-center gap-4">
              <div className="grid size-20 place-items-center rounded-full border-4 border-cyan-300/70 text-3xl font-semibold text-cyan-200 shadow-[0_0_28px_rgba(34,211,238,0.35)]">
                78
              </div>
              <div className="flex flex-col gap-1">
                <span className="text-xs text-sidebar-foreground/65">CEFR B1</span>
                <span className="text-2xl font-semibold text-cyan-200">B1</span>
              </div>
            </div>
            <Progress value={62} className="mt-4" />
          </div>
        </SidebarHeader>
        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupContent>
              <SidebarMenu>
                {nav.map((item) => {
                  const Icon = item.icon;
                  return (
                    <SidebarMenuItem key={item.href}>
                      <SidebarMenuButton
                        tooltip={item.label}
                        isActive={isActivePath(pathname, item.href)}
                        render={<Link href={item.href} />}
                        className="h-10 data-active:bg-cyan-300/12 data-active:text-cyan-100 data-active:ring-1 data-active:ring-cyan-300/25"
                      >
                        <Icon />
                        <span>{item.label}</span>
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
              <span className="text-lg font-semibold">12</span>
              <span className="text-xs text-sidebar-foreground/65">day streak</span>
            </div>
            <div className="mt-3 flex items-end gap-2">
              {[42, 68, 56, 62, 58, 74, 86].map((height, index) => (
                <span key={index} className="w-full rounded-sm bg-cyan-300/75" style={{ height: `${height / 4}px` }} />
              ))}
            </div>
          </div>
          <Separator className="bg-sidebar-border" />
          <div className="flex items-center gap-3 group-data-[collapsible=icon]:justify-center">
            <span className="grid size-9 place-items-center rounded-full bg-sidebar-accent text-sm font-semibold">AL</span>
            <div className="min-w-0 group-data-[collapsible=icon]:hidden">
              <p className="truncate text-sm font-medium">Alex Lee</p>
              <p className="truncate text-xs text-sidebar-foreground/60">alex.lee@fluentpal.ai</p>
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
            <Input className="h-9 bg-card pl-8" placeholder="Press Cmd+K to search..." />
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Badge variant="secondary" className="hidden md:inline-flex">
              <Flame data-icon="inline-start" />
              12 day streak
            </Badge>
            <Button variant="ghost" size="icon" aria-label="Language">
              <Globe2 />
            </Button>
            <Button variant="ghost" size="icon" aria-label="Notifications">
              <Bell />
            </Button>
            <Button variant="ghost" size="icon" aria-label="Theme">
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
  description,
  action,
  className,
}: {
  title: string;
  description: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("flex flex-col gap-4 md:flex-row md:items-end md:justify-between", className)}>
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-normal text-foreground md:text-3xl">{title}</h1>
          {title.toLowerCase().includes("practice") ? <Badge>Live</Badge> : null}
        </div>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground">{description}</p>
      </div>
      {action}
    </header>
  );
}
