import { sql } from "drizzle-orm";
import { sqliteTable, text, integer, real } from "drizzle-orm/sqlite-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

// Main inventory table
export const inventory = sqliteTable("inventory", {
  itemNumber: text("item_number").primaryKey(),
  description: text("description"),
  quantity: integer("quantity").default(0).notNull(),
  unit: text("unit"),
  regularPrice: real("regular_price"),
  upc: text("upc"),
  ean: text("ean"),
  dealerBarCode: text("dealer_bar_code"),
  lastUpdated: integer("last_updated", { mode: "timestamp" }).$defaultFn(() => new Date()),
  addDate: integer("add_date", { mode: "timestamp" }).$defaultFn(() => new Date()),
});

// Inventory lots for tracking purchase batches
export const inventoryLots = sqliteTable("inventory_lots", {
  lotId: integer("lot_id", { mode: "number" }).primaryKey({ autoIncrement: true }),
  itemNumber: text("item_number").notNull().references(() => inventory.itemNumber),
  quantity: integer("quantity").default(0).notNull(),
  netPrice: real("net_price"),
  netAmount: real("net_amount"),
  labelPrice: real("label_price"),
  msrp: real("msrp"),
  purchaseDate: integer("purchase_date", { mode: "timestamp" }),
  lotReference: text("lot_reference"),
});

// Counting table for inventory counts
export const counting = sqliteTable("counting", {
  id: integer("id", { mode: "number" }).primaryKey({ autoIncrement: true }),
  itemNumber: text("item_number").notNull().references(() => inventory.itemNumber),
  quantity: integer("quantity").notNull(),
  countDate: integer("count_date", { mode: "timestamp" }).$defaultFn(() => new Date()),
  finalized: integer("finalized", { mode: "boolean" }).default(false).notNull(),
});

// Categories table
export const categories = sqliteTable("categories", {
  id: integer("id", { mode: "number" }).primaryKey({ autoIncrement: true }),
  name: text("name").notNull().unique(),
  description: text("description"),
  createdAt: integer("created_at", { mode: "timestamp" }).$defaultFn(() => new Date()),
});

// Item categories junction table
export const itemCategories = sqliteTable("item_categories", {
  id: integer("id", { mode: "number" }).primaryKey({ autoIncrement: true }),
  itemNumber: text("item_number").notNull().references(() => inventory.itemNumber),
  categoryId: integer("category_id").notNull().references(() => categories.id),
});

// Insert schemas
export const insertInventorySchema = createInsertSchema(inventory).omit({ 
  lastUpdated: true,
  addDate: true 
});

export const insertInventoryLotSchema = createInsertSchema(inventoryLots).omit({ 
  lotId: true 
});

export const insertCountingSchema = createInsertSchema(counting).omit({ 
  id: true,
  countDate: true 
});

export const insertCategorySchema = createInsertSchema(categories).omit({ 
  id: true,
  createdAt: true 
});

// Types
export type InsertInventory = z.infer<typeof insertInventorySchema>;
export type Inventory = typeof inventory.$inferSelect;

export type InsertInventoryLot = z.infer<typeof insertInventoryLotSchema>;
export type InventoryLot = typeof inventoryLots.$inferSelect;

export type InsertCounting = z.infer<typeof insertCountingSchema>;
export type Counting = typeof counting.$inferSelect;

export type InsertCategory = z.infer<typeof insertCategorySchema>;
export type Category = typeof categories.$inferSelect;
