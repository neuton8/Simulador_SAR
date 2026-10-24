import { ProcessingWorkspace } from "@/components/processing/ProcessingWorkspace";
import { CatalogProvider } from "@/lib/api/CatalogProvider";

export default function ProcessingPage() {
  return (
    <CatalogProvider>
      <ProcessingWorkspace />
    </CatalogProvider>
  );
}
