import { Route, Switch } from "wouter";
import InventoryPage from "./pages/inventory";
import CountingPage from "./pages/counting";
import ReportsPage from "./pages/reports";
import CategoriesPage from "./pages/categories";
import NotFound from "./pages/not-found";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Switch>
        <Route path="/" component={InventoryPage} />
        <Route path="/counting" component={CountingPage} />
        <Route path="/reports" component={ReportsPage} />
        <Route path="/categories" component={CategoriesPage} />
        <Route component={NotFound} />
      </Switch>
    </div>
  );
}
