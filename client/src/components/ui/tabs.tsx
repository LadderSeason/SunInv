import * as React from "react";
import { cn } from "@/lib/utils";

const Tabs = ({ children, defaultValue }: { children: React.ReactNode; defaultValue?: string; className?: string }) => {
  const [value, setValue] = React.useState(defaultValue);
  return <div>{React.Children.map(children, child => React.isValidElement(child) ? React.cloneElement(child as any, { value, setValue }) : child)}</div>;
};

const TabsList = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <div className={cn("inline-flex h-10 items-center justify-center rounded-md bg-gray-100 p-1", className)}>{children}</div>
);

const TabsTrigger = ({ value, children, setValue, className }: any) => (
  <button onClick={() => setValue?.(value)} className={cn("inline-flex items-center justify-center px-3 py-1.5 text-sm font-medium rounded-sm hover:bg-white", className)}>
    {children}
  </button>
);

const TabsContent = ({ value, children, value: tabValue }: any) => {
  return tabValue === value ? <div className="mt-4">{children}</div> : null;
};

export { Tabs, TabsList, TabsTrigger, TabsContent };
