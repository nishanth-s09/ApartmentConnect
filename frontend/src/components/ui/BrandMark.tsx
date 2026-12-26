import { Building2 } from "lucide-react";

export function BrandMark({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <span className="h-9 w-9 rounded-control bg-deep-teal text-warm-ivory inline-flex items-center justify-center shrink-0">
        <Building2 className="h-5 w-5" aria-hidden="true" />
      </span>
      {!compact && (
        <span className="font-display font-bold text-deep-teal tracking-tight text-[18px]">
          ApartmentConnect
        </span>
      )}
    </span>
  );
}
