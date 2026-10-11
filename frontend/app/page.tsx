"use client";
import { useRouter } from "next/navigation";
import UploadZone from "@/components/UploadZone";
import { setPendingFile } from "@/lib/pendingUpload";

export default function Home() {
  const router = useRouter();
  return (
    <div className="container-page py-10">
      <UploadZone onPick={(f) => { setPendingFile(f); router.push("/analyze"); }} />
    </div>
  );
}
