import * as React from "react";
import { cn } from "@/lib/utils";

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {}

const Select = ({ children, ...props }: { children: React.ReactNode; value?: string; onValueChange?: (value: string) => void }) => {
  return <div>{children}</div>;
};

const SelectTrigger = React.forwardRef<HTMLButtonElement, React.ButtonHTMLAttributes<HTMLButtonElement>>(
  ({ className, children, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(
        "flex h-10 w-full items-center justify-between rounded-md border border-gray-300 bg-white px-3 py-2 text-sm ring-offset-white placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500",
        className
      )}
      {...props}
    >
      {children}
    </button>
  )
);
SelectTrigger.displayName = "SelectTrigger";

const SelectValue = ({ placeholder }: { placeholder?: string }) => <span>{placeholder}</span>;
const SelectContent = ({ children }: { children: React.ReactNode }) => <div className="mt-2 rounded-md border bg-white p-1 shadow-lg">{children}</div>;
const SelectItem = ({ value, children }: { value: string; children: React.ReactNode }) => <div className="px-2 py-1.5 text-sm hover:bg-gray-100 cursor-pointer">{children}</div>;

export { Select, SelectTrigger, SelectValue, SelectContent, SelectItem };
