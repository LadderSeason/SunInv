import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "wouter";
import { Search, Upload, Package, Plus, BarChart3, Hash, Boxes } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "sonner";

export default function InventoryPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [filterOption, setFilterOption] = useState("all");
  const [barcodeUpdate, setBarcodeUpdate] = useState("");
  const [itemNumberUpdate, setItemNumberUpdate] = useState("");
  const [newQuantity, setNewQuantity] = useState(0);
  const queryClient = useQueryClient();

  // Fetch inventory with lots
  const { data: inventory = [], isLoading } = useQuery({
    queryKey: ["/api/inventory?withLots=true"],
  });

  // Filter inventory
  const filteredInventory = inventory.filter((item: any) => {
    // Apply search filter
    const matchesSearch = !searchTerm || 
      item.itemNumber?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.upc?.includes(searchTerm) ||
      item.ean?.includes(searchTerm);

    if (!matchesSearch) return false;

    // Apply quantity filter
    switch (filterOption) {
      case "in-stock":
        return item.quantity > 0;
      case "out-of-stock":
        return item.quantity === 0;
      case "low-stock":
        return item.quantity > 0 && item.quantity <= 5;
      default:
        return true;
    }
  });

  // Calculate totals
  const totalItems = filteredInventory.length;
  const totalUnits = filteredInventory.reduce((sum: number, item: any) => sum + (item.quantity || 0), 0);
  const totalValue = filteredInventory.reduce((sum: number, item: any) => 
    sum + ((item.quantity || 0) * (item.netPrice || 0)), 0
  );

  // Barcode lookup
  const { data: barcodeItem } = useQuery({
    queryKey: [`/api/inventory/barcode/${barcodeUpdate}`],
    enabled: !!barcodeUpdate && barcodeUpdate.length > 3,
  });

  // Quick quantity update mutation
  const updateQuantityMutation = useMutation({
    mutationFn: async ({ itemNumber, quantity }: { itemNumber: string; quantity: number }) => {
      // Create a count entry instead of directly updating
      const res = await fetch("/api/counts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ itemNumber, quantity }),
      });
      if (!res.ok) throw new Error("Failed to add count");
      return res.json();
    },
    onSuccess: () => {
      toast.success("Added to counting table. Go to Counting page to finalize.");
      setBarcodeUpdate("");
      setItemNumberUpdate("");
      setNewQuantity(0);
      queryClient.invalidateQueries({ queryKey: ["/api/counts"] });
    },
    onError: () => {
      toast.error("Failed to update quantity");
    },
  });

  // CSV Import mutation
  const importMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch("/api/inventory/import", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Failed to import");
      return res.json();
    },
    onSuccess: (data) => {
      toast.success(`Imported ${data.total} items (${data.created} new, ${data.updated} updated)`);
      queryClient.invalidateQueries({ queryKey: ["/api/inventory"] });
    },
    onError: (error: Error) => {
      toast.error(`Import failed: ${error.message}`);
    },
  });

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      importMutation.mutate(file);
    }
  };

  const handleQuickUpdate = () => {
    const itemNumber = barcodeItem?.itemNumber || itemNumberUpdate;
    if (itemNumber && newQuantity >= 0) {
      updateQuantityMutation.mutate({ itemNumber, quantity: newQuantity });
    } else {
      toast.error("Please enter a valid item and quantity");
    }
  };

  const handleExport = () => {
    // Convert to CSV
    const headers = ["Item Number", "Description", "Quantity", "Unit", "Regular Price", "Net Price", "Net Amount", "Label Price", "MSRP", "UPC", "EAN"];
    const rows = filteredInventory.map((item: any) => [
      item.itemNumber,
      item.description,
      item.quantity,
      item.unit,
      item.regularPrice,
      item.netPrice,
      item.netAmount,
      item.labelPrice,
      item.msrp,
      item.upc,
      item.ean,
    ]);

    const csv = [headers, ...rows].map(row => row.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `inventory_export_${new Date().toISOString().split("T")[0]}.csv`;
    a.click();
    toast.success("Exported inventory to CSV");
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex">
              <div className="flex-shrink-0 flex items-center">
                <Package className="h-8 w-8 text-blue-600" />
                <span className="ml-2 text-xl font-bold text-gray-900">Inventory System</span>
              </div>
              <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
                <Link href="/" className="border-blue-500 text-gray-900 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  Inventory
                </Link>
                <Link href="/counting" className="border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  <Hash className="h-4 w-4 mr-1" />
                  Counting
                </Link>
                <Link href="/reports" className="border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  <BarChart3 className="h-4 w-4 mr-1" />
                  Reports
                </Link>
                <Link href="/categories" className="border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  <Boxes className="h-4 w-4 mr-1" />
                  Categories
                </Link>
              </div>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Inventory Management</h1>

        <Tabs defaultValue="view" className="w-full">
          <TabsList>
            <TabsTrigger value="view">View/Search Inventory</TabsTrigger>
            <TabsTrigger value="import">Add/Import Inventory</TabsTrigger>
          </TabsList>

          <TabsContent value="view" className="space-y-6">
            {/* Search and Filter */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-semibold mb-4">🔍 Search & Filter</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <Label htmlFor="search">Search Inventory</Label>
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                    <Input
                      id="search"
                      type="text"
                      placeholder="Item #, Description, or Barcode"
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="pl-10"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="filter">Filter</Label>
                  <Select value={filterOption} onValueChange={setFilterOption}>
                    <SelectTrigger id="filter">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Items</SelectItem>
                      <SelectItem value="in-stock">In Stock Only (Qty &gt; 0)</SelectItem>
                      <SelectItem value="out-of-stock">Out of Stock (Qty = 0)</SelectItem>
                      <SelectItem value="low-stock">Low Stock (Qty &le; 5)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="mt-4 flex justify-between items-center">
                <div className="grid grid-cols-3 gap-4">
                  <div>
                    <div className="text-sm text-gray-500">Showing Items</div>
                    <div className="text-2xl font-bold">{totalItems.toLocaleString()}</div>
                  </div>
                  <div>
                    <div className="text-sm text-gray-500">Total Units</div>
                    <div className="text-2xl font-bold">{totalUnits.toLocaleString()}</div>
                  </div>
                  <div>
                    <div className="text-sm text-gray-500">Total Value</div>
                    <div className="text-2xl font-bold">${totalValue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
                  </div>
                </div>
                <Button onClick={handleExport}>Export Results</Button>
              </div>
            </div>

            {/* Inventory Table */}
            <div className="bg-white rounded-lg shadow overflow-hidden">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Item Number</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Description</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Quantity</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Unit</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Net Price</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">MSRP</th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {isLoading ? (
                      <tr>
                        <td colSpan={6} className="px-6 py-4 text-center text-gray-500">Loading...</td>
                      </tr>
                    ) : filteredInventory.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="px-6 py-4 text-center text-gray-500">No items found</td>
                      </tr>
                    ) : (
                      filteredInventory.map((item: any) => (
                        <tr key={item.itemNumber} className="hover:bg-gray-50">
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{item.itemNumber}</td>
                          <td className="px-6 py-4 text-sm text-gray-900">{item.description}</td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{item.quantity}</td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.unit}</td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.netPrice?.toFixed(2) || "0.00"}</td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.msrp?.toFixed(2) || "0.00"}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Quick Quantity Update */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-semibold mb-4">Quick Quantity Update</h2>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div>
                  <Label htmlFor="barcode">Barcode/UPC</Label>
                  <Input
                    id="barcode"
                    type="text"
                    placeholder="Scan or enter barcode"
                    value={barcodeUpdate}
                    onChange={(e) => {
                      setBarcodeUpdate(e.target.value);
                      setItemNumberUpdate("");
                    }}
                  />
                  {barcodeItem && (
                    <div className="mt-1 text-sm text-green-600">
                      Found: {barcodeItem.itemNumber} - Current: {barcodeItem.quantity}
                    </div>
                  )}
                </div>
                {!barcodeUpdate && (
                  <div>
                    <Label htmlFor="itemNumber">Item Number</Label>
                    <Input
                      id="itemNumber"
                      type="text"
                      placeholder="Enter item number"
                      value={itemNumberUpdate}
                      onChange={(e) => setItemNumberUpdate(e.target.value)}
                    />
                  </div>
                )}
                <div>
                  <Label htmlFor="newQty">New Quantity</Label>
                  <Input
                    id="newQty"
                    type="number"
                    min="0"
                    value={newQuantity}
                    onChange={(e) => setNewQuantity(parseInt(e.target.value) || 0)}
                  />
                </div>
                <div className="flex items-end">
                  <Button 
                    onClick={handleQuickUpdate}
                    disabled={updateQuantityMutation.isPending}
                    className="w-full"
                  >
                    Update Quantity
                  </Button>
                </div>
              </div>
            </div>
          </TabsContent>

          <TabsContent value="import" className="space-y-6">
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-semibold mb-4">Import Inventory</h2>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="csv-upload">Upload CSV File</Label>
                  <div className="mt-2">
                    <Input
                      id="csv-upload"
                      type="file"
                      accept=".csv"
                      onChange={handleFileUpload}
                      disabled={importMutation.isPending}
                    />
                  </div>
                  <p className="mt-2 text-sm text-gray-500">
                    CSV should include columns: Item Number, Description, Qty, U/M, Regular Price, NetPrice, MSRP, UPC, EAN, etc.
                  </p>
                </div>
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
