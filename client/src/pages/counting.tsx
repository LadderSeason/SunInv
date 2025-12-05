import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "wouter";
import { Package, Hash, BarChart3, Boxes, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "sonner";

export default function CountingPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [newQuantity, setNewQuantity] = useState(0);
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const queryClient = useQueryClient();

  // Fetch pending counts
  const { data: pendingCounts = [] } = useQuery({
    queryKey: ["/api/counts?finalized=false&withInventory=true"],
  });

  // Search inventory
  const { data: searchResults = [] } = useQuery({
    queryKey: [`/api/inventory?search=${searchTerm}`],
    enabled: searchTerm.length > 2,
  });

  // Add count mutation
  const addCountMutation = useMutation({
    mutationFn: async ({ itemNumber, quantity }: { itemNumber: string; quantity: number }) => {
      const res = await fetch("/api/counts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ itemNumber, quantity }),
      });
      if (!res.ok) throw new Error("Failed to add count");
      return res.json();
    },
    onSuccess: () => {
      toast.success("Count added successfully");
      setSearchTerm("");
      setNewQuantity(0);
      setSelectedItem(null);
      queryClient.invalidateQueries({ queryKey: ["/api/counts"] });
    },
  });

  // Finalize counts mutation
  const finalizeCountsMutation = useMutation({
    mutationFn: async (countIds: number[]) => {
      const res = await fetch("/api/counts/finalize-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ countIds }),
      });
      if (!res.ok) throw new Error("Failed to finalize counts");
      return res.json();
    },
    onSuccess: () => {
      toast.success("Counts finalized successfully");
      queryClient.invalidateQueries({ queryKey: ["/api/counts"] });
      queryClient.invalidateQueries({ queryKey: ["/api/inventory"] });
    },
  });

  // Delete count mutation
  const deleteCountMutation = useMutation({
    mutationFn: async (countId: number) => {
      const res = await fetch(`/api/counts/${countId}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Failed to delete count");
      return res.json();
    },
    onSuccess: () => {
      toast.success("Count deleted");
      queryClient.invalidateQueries({ queryKey: ["/api/counts"] });
    },
  });

  const handleAddCount = () => {
    if (selectedItem && newQuantity >= 0) {
      addCountMutation.mutate({ itemNumber: selectedItem.itemNumber, quantity: newQuantity });
    }
  };

  const handleFinalizeAll = () => {
    const countIds = pendingCounts.map((c: any) => c.id);
    if (countIds.length > 0) {
      finalizeCountsMutation.mutate(countIds);
    }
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
                <Link href="/" className="border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  Inventory
                </Link>
                <Link href="/counting" className="border-blue-500 text-gray-900 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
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
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Inventory Counting</h1>

        <Tabs defaultValue="scan" className="w-full">
          <TabsList>
            <TabsTrigger value="scan">Scan & Count</TabsTrigger>
            <TabsTrigger value="review">Review & Finalize</TabsTrigger>
          </TabsList>

          <TabsContent value="scan" className="space-y-6">
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-semibold mb-4">Add Count</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <Label htmlFor="search">Search Item</Label>
                  <Input
                    id="search"
                    type="text"
                    placeholder="Item #, description, barcode, or EAN"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                  {searchResults.length > 0 && (
                    <div className="mt-2 border rounded-md max-h-60 overflow-y-auto">
                      {searchResults.map((item: any) => (
                        <div
                          key={item.itemNumber}
                          className="p-2 hover:bg-gray-50 cursor-pointer border-b last:border-b-0"
                          onClick={() => {
                            setSelectedItem(item);
                            setNewQuantity(item.quantity || 0);
                            setSearchTerm("");
                          }}
                        >
                          <div className="font-medium">{item.itemNumber}</div>
                          <div className="text-sm text-gray-600">{item.description}</div>
                          <div className="text-xs text-gray-500">Current: {item.quantity}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {selectedItem && (
                <div className="mt-4 p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-4">
                    <div>
                      <div className="font-medium">{selectedItem.itemNumber}</div>
                      <div className="text-sm text-gray-600">{selectedItem.description}</div>
                      <div className="text-sm text-gray-500">Current Quantity: {selectedItem.quantity}</div>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label htmlFor="newCount">New Count</Label>
                      <Input
                        id="newCount"
                        type="number"
                        min="0"
                        value={newQuantity}
                        onChange={(e) => setNewQuantity(parseInt(e.target.value) || 0)}
                      />
                    </div>
                    <div className="flex items-end">
                      <Button onClick={handleAddCount} className="w-full">
                        Add to Count
                      </Button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="review" className="space-y-6">
            <div className="bg-white p-6 rounded-lg shadow">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold">Pending Counts</h2>
                <Button 
                  onClick={handleFinalizeAll}
                  disabled={pendingCounts.length === 0 || finalizeCountsMutation.isPending}
                >
                  <Check className="h-4 w-4 mr-2" />
                  Finalize All ({pendingCounts.length})
                </Button>
              </div>

              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Item Number</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Current</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">New Count</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Difference</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {pendingCounts.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="px-6 py-4 text-center text-gray-500">No pending counts</td>
                      </tr>
                    ) : (
                      pendingCounts.map((count: any) => {
                        const difference = count.quantity - (count.currentQuantity || 0);
                        return (
                          <tr key={count.id}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">{count.itemNumber}</td>
                            <td className="px-6 py-4 text-sm">{count.description}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm">{count.currentQuantity}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">{count.quantity}</td>
                            <td className={`px-6 py-4 whitespace-nowrap text-sm font-medium ${difference > 0 ? 'text-green-600' : difference < 0 ? 'text-red-600' : 'text-gray-900'}`}>
                              {difference > 0 ? '+' : ''}{difference}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm">
                              <Button
                                variant="destructive"
                                size="sm"
                                onClick={() => deleteCountMutation.mutate(count.id)}
                              >
                                Delete
                              </Button>
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
