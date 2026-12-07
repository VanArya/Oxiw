import { EmptyState } from "@/components/empty-state";
export default function Loading() {
  return <main className="container" style={{ paddingBlock: 60 }}><EmptyState title="در حال بارگذاری" description="کمی صبر کن..." /></main>;
}
