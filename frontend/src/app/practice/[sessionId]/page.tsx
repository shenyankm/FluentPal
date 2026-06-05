import { PracticeRoom } from "@/components/PracticeRoom";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function PracticeSessionPage() {
  return (
    <AppShell>
      <PageHeader title="Realtime practice room" description="Speak with the AI coach, watch subtitles, receive after-turn corrections, and end the session for a report." />
      <PracticeRoom />
    </AppShell>
  );
}
