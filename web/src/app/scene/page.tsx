import { SceneWorkspace } from "@/components/scene/SceneWorkspace";
import { CatalogProvider } from "@/lib/api/CatalogProvider";

export default function ScenePage() {
  return (
    <CatalogProvider>
      <SceneWorkspace />
    </CatalogProvider>
  );
}
