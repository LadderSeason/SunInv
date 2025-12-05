import { db } from "./db";
import { 
  inventory, inventoryLots, counting, categories, itemCategories,
  type InsertInventory, type InsertInventoryLot, type InsertCounting, type InsertCategory
} from "../shared/schema";
import { eq, or, like, and, sql, desc } from "drizzle-orm";

export const storage = {
  // ===== INVENTORY OPERATIONS =====
  
  async getInventory(searchTerm?: string) {
    if (searchTerm) {
      return await db.select().from(inventory).where(
        or(
          like(inventory.itemNumber, `%${searchTerm}%`),
          like(inventory.description, `%${searchTerm}%`),
          like(inventory.upc, `%${searchTerm}%`),
          like(inventory.ean, `%${searchTerm}%`),
          like(inventory.dealerBarCode, `%${searchTerm}%`)
        )
      );
    }
    return await db.select().from(inventory);
  },

  async getInventoryWithLots() {
    // Get inventory with aggregated lot information
    const items = await db
      .select({
        itemNumber: inventory.itemNumber,
        description: inventory.description,
        quantity: inventory.quantity,
        unit: inventory.unit,
        regularPrice: inventory.regularPrice,
        upc: inventory.upc,
        ean: inventory.ean,
        dealerBarCode: inventory.dealerBarCode,
        lastUpdated: inventory.lastUpdated,
        addDate: inventory.addDate,
        netPrice: sql<number>`AVG(${inventoryLots.netPrice})`.as("net_price"),
        netAmount: sql<number>`SUM(${inventoryLots.netAmount})`.as("net_amount"),
        labelPrice: sql<number>`AVG(${inventoryLots.labelPrice})`.as("label_price"),
        msrp: sql<number>`AVG(${inventoryLots.msrp})`.as("msrp"),
      })
      .from(inventory)
      .leftJoin(inventoryLots, eq(inventory.itemNumber, inventoryLots.itemNumber))
      .groupBy(inventory.itemNumber);
    
    return items;
  },

  async getInventoryItem(itemNumber: string) {
    const items = await db.select().from(inventory).where(eq(inventory.itemNumber, itemNumber));
    return items[0];
  },

  async createInventoryItem(item: InsertInventory) {
    return await db.insert(inventory).values(item).returning();
  },

  async updateInventoryItem(itemNumber: string, updates: Partial<InsertInventory>) {
    return await db.update(inventory)
      .set({ ...updates, lastUpdated: new Date() })
      .where(eq(inventory.itemNumber, itemNumber))
      .returning();
  },

  async updateInventoryQuantity(itemNumber: string, quantity: number) {
    return await db.update(inventory)
      .set({ quantity, lastUpdated: new Date() })
      .where(eq(inventory.itemNumber, itemNumber))
      .returning();
  },

  async deleteInventoryItem(itemNumber: string) {
    // Delete related lots and counts first
    await db.delete(inventoryLots).where(eq(inventoryLots.itemNumber, itemNumber));
    await db.delete(counting).where(eq(counting.itemNumber, itemNumber));
    await db.delete(itemCategories).where(eq(itemCategories.itemNumber, itemNumber));
    return await db.delete(inventory).where(eq(inventory.itemNumber, itemNumber));
  },

  async lookupBarcode(barcode: string) {
    const items = await db.select().from(inventory).where(
      or(
        eq(inventory.upc, barcode),
        eq(inventory.ean, barcode),
        eq(inventory.dealerBarCode, barcode)
      )
    );
    return items[0];
  },

  // ===== INVENTORY LOTS OPERATIONS =====

  async createInventoryLot(lot: InsertInventoryLot) {
    return await db.insert(inventoryLots).values(lot).returning();
  },

  async getLotsForItem(itemNumber: string) {
    return await db.select().from(inventoryLots)
      .where(eq(inventoryLots.itemNumber, itemNumber))
      .orderBy(desc(inventoryLots.purchaseDate));
  },

  async deleteLot(lotId: number) {
    return await db.delete(inventoryLots).where(eq(inventoryLots.lotId, lotId));
  },

  // ===== COUNTING OPERATIONS =====

  async getCounts(finalized?: boolean) {
    if (finalized !== undefined) {
      return await db.select().from(counting)
        .where(eq(counting.finalized, finalized))
        .orderBy(desc(counting.countDate));
    }
    return await db.select().from(counting).orderBy(desc(counting.countDate));
  },

  async getCountsWithInventory() {
    return await db
      .select({
        id: counting.id,
        itemNumber: counting.itemNumber,
        quantity: counting.quantity,
        countDate: counting.countDate,
        finalized: counting.finalized,
        description: inventory.description,
        currentQuantity: inventory.quantity,
        unit: inventory.unit,
      })
      .from(counting)
      .leftJoin(inventory, eq(counting.itemNumber, inventory.itemNumber))
      .where(eq(counting.finalized, false))
      .orderBy(desc(counting.countDate));
  },

  async createCount(count: InsertCounting) {
    return await db.insert(counting).values(count).returning();
  },

  async finalizeCount(countId: number) {
    // Get the count
    const counts = await db.select().from(counting).where(eq(counting.id, countId));
    if (counts.length === 0) throw new Error("Count not found");
    
    const count = counts[0];
    
    // Update inventory quantity
    await this.updateInventoryQuantity(count.itemNumber, count.quantity);
    
    // Mark count as finalized
    return await db.update(counting)
      .set({ finalized: true })
      .where(eq(counting.id, countId))
      .returning();
  },

  async finalizeCounts(countIds: number[]) {
    const results = [];
    for (const id of countIds) {
      results.push(await this.finalizeCount(id));
    }
    return results;
  },

  async deleteCount(countId: number) {
    return await db.delete(counting).where(eq(counting.id, countId));
  },

  // ===== CATEGORIES OPERATIONS =====

  async getCategories() {
    return await db.select().from(categories);
  },

  async createCategory(category: InsertCategory) {
    return await db.insert(categories).values(category).returning();
  },

  async deleteCategory(categoryId: number) {
    // Delete category associations first
    await db.delete(itemCategories).where(eq(itemCategories.categoryId, categoryId));
    return await db.delete(categories).where(eq(categories.id, categoryId));
  },

  async addItemToCategory(itemNumber: string, categoryId: number) {
    return await db.insert(itemCategories).values({ itemNumber, categoryId }).returning();
  },

  async removeItemFromCategory(itemNumber: string, categoryId: number) {
    return await db.delete(itemCategories).where(
      and(
        eq(itemCategories.itemNumber, itemNumber),
        eq(itemCategories.categoryId, categoryId)
      )
    );
  },

  async getItemCategories(itemNumber: string) {
    return await db
      .select({
        id: categories.id,
        name: categories.name,
        description: categories.description,
      })
      .from(itemCategories)
      .innerJoin(categories, eq(itemCategories.categoryId, categories.id))
      .where(eq(itemCategories.itemNumber, itemNumber));
  },

  async getCategoryItems(categoryId: number) {
    return await db
      .select({
        itemNumber: inventory.itemNumber,
        description: inventory.description,
        quantity: inventory.quantity,
        unit: inventory.unit,
        regularPrice: inventory.regularPrice,
      })
      .from(itemCategories)
      .innerJoin(inventory, eq(itemCategories.itemNumber, inventory.itemNumber))
      .where(eq(itemCategories.categoryId, categoryId));
  },

  // ===== BULK IMPORT =====

  async bulkImportInventory(items: Array<{
    itemNumber: string;
    description?: string;
    quantity?: number;
    unit?: string;
    regularPrice?: number;
    netPrice?: number;
    netAmount?: number;
    labelPrice?: number;
    msrp?: number;
    upc?: string;
    ean?: string;
    dealerBarCode?: string;
  }>) {
    const results = { created: 0, updated: 0 };

    for (const item of items) {
      const existing = await this.getInventoryItem(item.itemNumber);
      
      if (existing) {
        // Update existing item
        await this.updateInventoryItem(item.itemNumber, {
          description: item.description,
          quantity: item.quantity || 0,
          unit: item.unit,
          regularPrice: item.regularPrice,
          upc: item.upc,
          ean: item.ean,
          dealerBarCode: item.dealerBarCode,
        });

        // If price info exists, create/update lot
        if (item.netPrice || item.labelPrice || item.msrp) {
          await this.createInventoryLot({
            itemNumber: item.itemNumber,
            quantity: item.quantity || 0,
            netPrice: item.netPrice,
            netAmount: item.netAmount,
            labelPrice: item.labelPrice,
            msrp: item.msrp,
            purchaseDate: new Date(),
            lotReference: `LOT-${item.itemNumber}-${Date.now()}`,
          });
        }

        results.updated++;
      } else {
        // Create new item
        await this.createInventoryItem({
          itemNumber: item.itemNumber,
          description: item.description,
          quantity: item.quantity || 0,
          unit: item.unit,
          regularPrice: item.regularPrice,
          upc: item.upc,
          ean: item.ean,
          dealerBarCode: item.dealerBarCode,
        });

        // Create first lot if price info exists
        if (item.netPrice || item.labelPrice || item.msrp) {
          await this.createInventoryLot({
            itemNumber: item.itemNumber,
            quantity: item.quantity || 0,
            netPrice: item.netPrice,
            netAmount: item.netAmount,
            labelPrice: item.labelPrice,
            msrp: item.msrp,
            purchaseDate: new Date(),
            lotReference: `LOT-${item.itemNumber}-1`,
          });
        }

        results.created++;
      }
    }

    return results;
  },
};
