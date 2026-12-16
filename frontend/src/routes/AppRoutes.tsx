import { CampaignsPage } from "../features/campaigns/CampaignsPage";
import { ContactsPage } from "../features/contacts/ContactsPage";
import { useSyncExternalStore } from "react";
import { nav } from "./navigation";
import type { Page } from "../types/navigation";
import { AppLayout } from "../layouts/AppLayout";
import { DashboardPage } from "../pages/DashboardPage";
import { ReleasesPage } from "../features/releases/ReleasesPage";
import { OrdersPage } from "../features/orders/OrdersPage";
import { EconomicsPage } from "../features/economics/EconomicsPage";
import { ModulePage } from "../pages/ModulePage";
function subscribe(callback: () => void) {
  window.addEventListener("hashchange", callback);
  return () => window.removeEventListener("hashchange", callback);
}
function currentPage(): Page {
  return (
    nav.find((n) => `#/${n.name.toLowerCase()}` === window.location.hash)
      ?.name ?? "Dashboard"
  );
}
export function AppRoutes() {
  const page = useSyncExternalStore(subscribe, currentPage);
  const selectPage = (p: Page) => {
    window.location.hash = `/${p.toLowerCase()}`;
  };
  return (
    <AppLayout page={page} selectPage={selectPage}>
      {page === "Dashboard" ? (
        <DashboardPage selectPage={selectPage} />
      ) : page === "Releases" ? (
        <ReleasesPage />
      ) : page === "Orders" ? (
        <OrdersPage />
      ) : page === "Economics" ? (
        <EconomicsPage />
      ) : page === "Campaigns" ? (
        <CampaignsPage />
      ) : page === "Contacts" ? (
        <ContactsPage />
      ) : (
        <ModulePage page={page} selectPage={selectPage} />
      )}
    </AppLayout>
  );
}
