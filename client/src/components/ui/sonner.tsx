import * as React from "react";

export const Toaster = () => <div id="toaster" />;

export const toast = {
  success: (message: string) => alert(`✓ ${message}`),
  error: (message: string) => alert(`✗ ${message}`),
};
