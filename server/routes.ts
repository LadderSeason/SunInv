import type { Express } from "express";
import { createServer, type Server } from "http";
import { storage } from "./storage";
import multer from "multer";
import { parse } from "csv-parse/sync";

// Configure multer for CSV uploads
const upload = multer({
  dest: "uploads/",
  limits: { fileSize: 10 * 1024 * 1024 }, // 10MB limit
});

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  
  // ===== INVENTORY ROUTES =====
  
  // Get all inventory with optional search
  app.get("/api/inventory", async (req, res) => {
    try {
      const searchTerm = req.query.search as string | undefined;
      const withLots = req.query.withLots === "true";
      
      const inventory = withLots 
        ? await storage.getInventoryWithLots()
        : await storage.getInventory(searchTerm);
      
      res.json(inventory);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch inventory" });
    }
  });

  // Get single inventory item
  app.get("/api/inventory/:itemNumber", async (req, res) => {
    try {
      const item = await storage.getInventoryItem(req.params.itemNumber);
      if (!item) {
        return res.status(404).json({ error: "Item not found" });
      }
      res.json(item);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch item" });
    }
  });

  // Create inventory item
  app.post("/api/inventory", async (req, res) => {
    try {
      const item = await storage.createInventoryItem(req.body);
      res.json(item);
    } catch (error) {
      res.status(500).json({ error: "Failed to create item" });
    }
  });

  // Update inventory item
  app.put("/api/inventory/:itemNumber", async (req, res) => {
    try {
      const item = await storage.updateInventoryItem(req.params.itemNumber, req.body);
      res.json(item);
    } catch (error) {
      res.status(500).json({ error: "Failed to update item" });
    }
  });

  // Update inventory quantity
  app.patch("/api/inventory/:itemNumber/quantity", async (req, res) => {
    try {
      const { quantity } = req.body;
      const item = await storage.updateInventoryQuantity(req.params.itemNumber, quantity);
      res.json(item);
    } catch (error) {
      res.status(500).json({ error: "Failed to update quantity" });
    }
  });

  // Delete inventory item
  app.delete("/api/inventory/:itemNumber", async (req, res) => {
    try {
      await storage.deleteInventoryItem(req.params.itemNumber);
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "Failed to delete item" });
    }
  });

  // Lookup by barcode
  app.get("/api/inventory/barcode/:barcode", async (req, res) => {
    try {
      const item = await storage.lookupBarcode(req.params.barcode);
      if (!item) {
        return res.status(404).json({ error: "Item not found" });
      }
      res.json(item);
    } catch (error) {
      res.status(500).json({ error: "Failed to lookup barcode" });
    }
  });

  // ===== INVENTORY LOTS ROUTES =====

  // Get lots for an item
  app.get("/api/inventory/:itemNumber/lots", async (req, res) => {
    try {
      const lots = await storage.getLotsForItem(req.params.itemNumber);
      res.json(lots);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch lots" });
    }
  });

  // Create inventory lot
  app.post("/api/lots", async (req, res) => {
    try {
      const lot = await storage.createInventoryLot(req.body);
      res.json(lot);
    } catch (error) {
      res.status(500).json({ error: "Failed to create lot" });
    }
  });

  // Delete lot
  app.delete("/api/lots/:lotId", async (req, res) => {
    try {
      await storage.deleteLot(parseInt(req.params.lotId));
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "Failed to delete lot" });
    }
  });

  // ===== COUNTING ROUTES =====

  // Get counts
  app.get("/api/counts", async (req, res) => {
    try {
      const finalized = req.query.finalized === "true" ? true : 
                       req.query.finalized === "false" ? false : 
                       undefined;
      
      const withInventory = req.query.withInventory === "true";
      
      const counts = withInventory 
        ? await storage.getCountsWithInventory()
        : await storage.getCounts(finalized);
      
      res.json(counts);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch counts" });
    }
  });

  // Create count
  app.post("/api/counts", async (req, res) => {
    try {
      const count = await storage.createCount(req.body);
      res.json(count);
    } catch (error) {
      res.status(500).json({ error: "Failed to create count" });
    }
  });

  // Finalize single count
  app.post("/api/counts/:countId/finalize", async (req, res) => {
    try {
      const count = await storage.finalizeCount(parseInt(req.params.countId));
      res.json(count);
    } catch (error) {
      res.status(500).json({ error: "Failed to finalize count" });
    }
  });

  // Finalize multiple counts
  app.post("/api/counts/finalize-batch", async (req, res) => {
    try {
      const { countIds } = req.body;
      const counts = await storage.finalizeCounts(countIds);
      res.json(counts);
    } catch (error) {
      res.status(500).json({ error: "Failed to finalize counts" });
    }
  });

  // Delete count
  app.delete("/api/counts/:countId", async (req, res) => {
    try {
      await storage.deleteCount(parseInt(req.params.countId));
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "Failed to delete count" });
    }
  });

  // ===== CATEGORIES ROUTES =====

  // Get all categories
  app.get("/api/categories", async (req, res) => {
    try {
      const categories = await storage.getCategories();
      res.json(categories);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch categories" });
    }
  });

  // Create category
  app.post("/api/categories", async (req, res) => {
    try {
      const category = await storage.createCategory(req.body);
      res.json(category);
    } catch (error) {
      res.status(500).json({ error: "Failed to create category" });
    }
  });

  // Delete category
  app.delete("/api/categories/:categoryId", async (req, res) => {
    try {
      await storage.deleteCategory(parseInt(req.params.categoryId));
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "Failed to delete category" });
    }
  });

  // Add item to category
  app.post("/api/categories/:categoryId/items/:itemNumber", async (req, res) => {
    try {
      const result = await storage.addItemToCategory(
        req.params.itemNumber,
        parseInt(req.params.categoryId)
      );
      res.json(result);
    } catch (error) {
      res.status(500).json({ error: "Failed to add item to category" });
    }
  });

  // Remove item from category
  app.delete("/api/categories/:categoryId/items/:itemNumber", async (req, res) => {
    try {
      await storage.removeItemFromCategory(
        req.params.itemNumber,
        parseInt(req.params.categoryId)
      );
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "Failed to remove item from category" });
    }
  });

  // Get categories for an item
  app.get("/api/inventory/:itemNumber/categories", async (req, res) => {
    try {
      const categories = await storage.getItemCategories(req.params.itemNumber);
      res.json(categories);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch item categories" });
    }
  });

  // Get items in a category
  app.get("/api/categories/:categoryId/items", async (req, res) => {
    try {
      const items = await storage.getCategoryItems(parseInt(req.params.categoryId));
      res.json(items);
    } catch (error) {
      res.status(500).json({ error: "Failed to fetch category items" });
    }
  });

  // ===== BULK IMPORT ROUTE =====

  app.post("/api/inventory/import", upload.single("file"), async (req, res) => {
    try {
      if (!req.file) {
        return res.status(400).json({ error: "No file uploaded" });
      }

      const fileContent = await import("fs").then(fs => 
        fs.promises.readFile(req.file!.path, "utf-8")
      );

      // Parse CSV
      const records = parse(fileContent, {
        columns: true,
        skip_empty_lines: true,
        trim: true,
      });

      // Map CSV columns to database format
      const items = records.map((record: any) => ({
        itemNumber: record["Item Number"] || record["item_number"],
        description: record["Description"] || record["description"],
        quantity: parseInt(record["Qty"] || record["quantity"] || "0"),
        unit: record["U/M"] || record["unit"],
        regularPrice: parseFloat(record["Regular Price"] || record["regular_price"] || "0"),
        netPrice: parseFloat(record["NetPrice"] || record["net_price"] || "0"),
        netAmount: parseFloat(record["NetAmount"] || record["net_amount"] || "0"),
        labelPrice: parseFloat(record["LabelPrice"] || record["label_price"] || "0"),
        msrp: parseFloat(record["MSRP"] || record["msrp"] || "0"),
        upc: record["UPC"] || record["upc"],
        ean: record["EAN"] || record["ean"],
        dealerBarCode: record["Dealer Bar Code"] || record["dealer_bar_code"],
      }));

      const results = await storage.bulkImportInventory(items);

      // Clean up uploaded file
      await import("fs").then(fs => 
        fs.promises.unlink(req.file!.path)
      );

      res.json({
        success: true,
        created: results.created,
        updated: results.updated,
        total: results.created + results.updated,
      });

    } catch (error) {
      console.error("Import error:", error);
      res.status(500).json({ 
        error: error instanceof Error ? error.message : "Failed to import file" 
      });
    }
  });

  return httpServer;
}
