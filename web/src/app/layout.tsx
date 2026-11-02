import type { Metadata } from "next";
import "./globals.css";
import "katex/dist/katex.min.css";
import "@avenra/liquid-glass/styles";
import { AmbientBackground } from "@/components/glass/AmbientBackground";
import { JobPill } from "@/components/glass/JobPill";
import { ModelPill } from "@/components/glass/ModelPill";
import { NavPill } from "@/components/glass/NavPill";
import { SystemStrip } from "@/components/glass/SystemStrip";

export const metadata: Metadata = {
  title: "SAR Simulator",
  description: "Design the signal, define the scene and follow the processing chain.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>
        <AmbientBackground />
        <SystemStrip />
        <NavPill />
        <ModelPill />
        <main>{children}</main>
        <JobPill />
      </body>
    </html>
  );
}
