import {
  LayoutDashboard,
  Disc3,
  ShoppingBag,
  ChartNoAxesCombined,
  Megaphone,
  ContactRound,
  Settings,
} from "lucide-react";
import type { Page } from "../types/navigation";
export const nav: { name: Page; icon: typeof LayoutDashboard }[] = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Releases", icon: Disc3 },
  { name: "Orders", icon: ShoppingBag },
  { name: "Economics", icon: ChartNoAxesCombined },
  { name: "Campaigns", icon: Megaphone },
  { name: "Contacts", icon: ContactRound },
  { name: "Settings", icon: Settings },
];
