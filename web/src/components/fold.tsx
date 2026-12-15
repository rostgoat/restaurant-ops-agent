"use client";

import { ChevronRight } from "lucide-react";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";

export function Fold({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Collapsible className="mt-3">
      <CollapsibleTrigger className="group flex items-center gap-1.5 font-heading text-base text-primary underline-offset-4 hover:underline">
        <ChevronRight className="size-4 transition-transform group-data-[state=open]:rotate-90" aria-hidden />
        {label}
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-3">{children}</CollapsibleContent>
    </Collapsible>
  );
}
