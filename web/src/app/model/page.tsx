import "@xyflow/react/dist/style.css";
import { Suspense } from "react";
import { ModelWorkspace } from "@/components/model/ModelWorkspace";
import { CatalogProvider } from "@/lib/api/CatalogProvider";

export default function ModelPage() {
  return (
    <CatalogProvider>
      <Suspense fallback={null}>
        <ModelWorkspace />
      </Suspense>
    </CatalogProvider>
  );
}
