import type { ComponentType } from "react";
import { ArrowUpRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { NumberTicker } from "@/components/ui/number-ticker";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";

type MetricCardProps = {
  label: string;
  value: string;
  detail: string;
  icon?: ComponentType<{ className?: string; "data-icon"?: string }>;
  trend?: string;
  progress?: number;
  accent?: "primary" | "accent" | "correction" | "neutral";
  animated?: boolean;
  className?: string;
};

export function parseMetric(value: string) {
  const match = value.match(/^(\d+(?:\.(\d+))?)(.*)$/);
  if (!match) {
    return null;
  }
  return {
    number: Number(match[1]),
    decimalPlaces: match[2]?.length ?? 0,
    suffix: match[3] ?? "",
  };
}

const accentClasses = {
  primary: "bg-primary/10 text-primary",
  accent: "bg-accent/25 text-accent-foreground",
  correction: "bg-correction/10 text-correction",
  neutral: "bg-muted text-muted-foreground",
};

export function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  trend,
  progress,
  accent = "primary",
  animated = false,
  className,
}: MetricCardProps) {
  const metric = parseMetric(value);

  return (
    <Card className={cn("relative rounded-lg", className)}>
      <CardHeader className="gap-2">
        <div className="flex items-center gap-3">
          {Icon ? (
            <span
              className={cn("grid size-9 place-items-center rounded-lg", accentClasses[accent])}
            >
              <Icon />
            </span>
          ) : null}
          <div className="min-w-0">
            <CardDescription>{label}</CardDescription>
            <CardTitle className="mt-1 text-2xl tabular-nums">
              {animated && metric ? (
                <>
                  <NumberTicker value={metric.number} decimalPlaces={metric.decimalPlaces} />
                  {metric.suffix}
                </>
              ) : (
                value
              )}
            </CardTitle>
          </div>
        </div>
        {trend ? (
          <CardAction>
            <Badge variant="secondary">
              <ArrowUpRight data-icon="inline-start" />
              {trend}
            </Badge>
          </CardAction>
        ) : null}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <p className="text-sm text-muted-foreground">{detail}</p>
        {typeof progress === "number" ? (
          <Progress value={Math.max(0, Math.min(100, progress))} />
        ) : null}
      </CardContent>
    </Card>
  );
}
