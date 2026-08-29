"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { clearToken } from "@/lib/api";

export default function Header({ crumb }: { crumb?: string }) {
  const router = useRouter();

  function logout() {
    clearToken();
    router.replace("/login");
  }

  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <div className="flex items-center gap-2 text-sm">
          <Link href="/" className="font-semibold text-ink">
            AMA Researcher
          </Link>
          {crumb && (
            <>
              <span className="text-muted">/</span>
              <span className="text-muted">{crumb}</span>
            </>
          )}
        </div>
        <button onClick={logout} className="text-sm text-muted hover:text-ink">
          Sign out
        </button>
      </div>
    </header>
  );
}
