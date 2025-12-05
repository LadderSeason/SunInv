import { useQuery } from "@tanstack/react-query";
import { Link } from "wouter";
import { Package, Hash, BarChart3, Boxes } from "lucide-react";

export default function ReportsPage() {
  const { data: inventory = [] } = useQuery({
    queryKey: ["/api/inventory?withLots=true"],
  });

  const totalItems = inventory.length;
  const totalValue = inventory.reduce((sum: number, item: any) => 
    sum + ((item.quantity || 0) * (item.netPrice || 0)), 0
  );
  const lowStockItems = inventory.filter((item: any) => item.quantity > 0 && item.quantity <= 5);
  const outOfStockItems = inventory.filter((item: any) => item.quantity === 0);

  return (
    <div className="min-h-screen bg-gray-50">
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
                <Link href="/counting" className="border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
                  <Hash className="h-4 w-4 mr-1" />
                  Counting
                </Link>
                <Link href="/reports" className="border-blue-500 text-gray-900 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium">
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

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Reports</h1>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="text-sm text-gray-500 mb-2">Total Items</div>
            <div className="text-3xl font-bold text-gray-900">{totalItems.toLocaleString()}</div>
          </div>
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="text-sm text-gray-500 mb-2">Total Inventory Value</div>
            <div className="text-3xl font-bold text-gray-900">${totalValue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
          </div>
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="text-sm text-gray-500 mb-2">Low Stock Items</div>
            <div className="text-3xl font-bold text-orange-600">{lowStockItems.length}</div>
          </div>
          <div className="bg-white p-6 rounded-lg shadow">
            <div className="text-sm text-gray-500 mb-2">Out of Stock</div>
            <div className="text-3xl font-bold text-red-600">{outOfStockItems.length}</div>
          </div>
        </div>

        {lowStockItems.length > 0 && (
          <div className="bg-white p-6 rounded-lg shadow mb-6">
            <h2 className="text-lg font-semibold mb-4">Low Stock Alert (≤ 5 units)</h2>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Item Number</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Quantity</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {lowStockItems.map((item: any) => (
                    <tr key={item.itemNumber}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">{item.itemNumber}</td>
                      <td className="px-6 py-4 text-sm">{item.description}</td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-orange-600 font-medium">{item.quantity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
