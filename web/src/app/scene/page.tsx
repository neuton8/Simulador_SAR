import { GlassPanel } from "@/components/glass/GlassPanel";

export default function ScenePage() {
  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <GlassPanel className="max-w-md px-8 py-6 text-center">
        <h1 className="text-xl font-semibold">Scene workspace</h1>
        <p className="mt-2 text-sm text-[var(--color-muted)]">Not built yet.</p>
      </GlassPanel>
    </div>
  );
}
