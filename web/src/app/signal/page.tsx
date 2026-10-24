import { SignalWorkspace } from "@/components/signal/SignalWorkspace";
import { CatalogProvider } from "@/lib/api/CatalogProvider";

export default function SignalPage() {
  return (
    <CatalogProvider>
      <SignalWorkspace />
    </CatalogProvider>
  );
}
