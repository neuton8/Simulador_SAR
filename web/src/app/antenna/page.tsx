import { AntennaWorkspace } from "@/components/antenna/AntennaWorkspace";
import { CatalogProvider } from "@/lib/api/CatalogProvider";

export default function AntennaPage() {
  return (
    <CatalogProvider>
      <AntennaWorkspace />
    </CatalogProvider>
  );
}
