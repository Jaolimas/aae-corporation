import { Session } from "@/components/session";
import { Shell } from "@/components/shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <Session><Shell>{children}</Shell></Session>;
}
