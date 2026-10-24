export function AmbientBackground() {
  return (
    <div
      aria-hidden
      className="pointer-events-none fixed inset-0 -z-20 overflow-hidden bg-[#05070d]"
    >
      <div className="absolute -top-40 -left-32 h-[34rem] w-[34rem] rounded-full bg-indigo-500/25 blur-[120px]" />
      <div className="absolute top-1/3 -right-40 h-[38rem] w-[38rem] rounded-full bg-teal-500/20 blur-[140px]" />
      <div className="absolute -bottom-48 left-1/4 h-[36rem] w-[36rem] rounded-full bg-violet-600/20 blur-[130px]" />
    </div>
  );
}
