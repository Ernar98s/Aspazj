import fs from "fs";
import path from "path";
import csv from "csv-parser";
import { prisma } from "../src/lib/prisma.js";
import { parsePrice } from "../src/utils/parsePrice.js";

const csvPath = path.resolve(process.cwd(), "data/products.csv");

function readCsv(filePath) {
  return new Promise((resolve, reject) => {
    const rows = [];

    fs.createReadStream(filePath)
      .pipe(csv())
      .on("data", (row) => rows.push(row))
      .on("end", () => resolve(rows))
      .on("error", reject);
  });
}

function normalizeRow(row) {
  const title = (row.title || "").trim();
  const category = (row.category || "Uncategorized").trim() || "Uncategorized";
  const sku = (row.sku || "").trim() || null;

  return {
    title,
    sku,
    description: (row.description || "").trim() || null,
    price: parsePrice(row.price),
    category,
    image: (row.image || "").trim() || null,
    stock: Number.parseInt(row.stock, 10) || 0,
  };
}

async function upsertProduct(product) {
  if (!product.title) {
    return;
  }

  if (product.sku) {
    await prisma.product.upsert({
      where: { sku: product.sku },
      update: {
        title: product.title,
        description: product.description,
        price: product.price,
        category: product.category,
        image: product.image,
        stock: product.stock,
      },
      create: product,
    });
    return;
  }

  const existing = await prisma.product.findFirst({
    where: {
      title: product.title,
      category: product.category,
    },
  });

  if (existing) {
    await prisma.product.update({
      where: { id: existing.id },
      data: {
        description: product.description,
        price: product.price,
        image: product.image,
        stock: product.stock,
      },
    });
    return;
  }

  await prisma.product.create({
    data: product,
  });
}

async function main() {
  const rows = await readCsv(csvPath);

  for (const row of rows) {
    const product = normalizeRow(row);
    await upsertProduct(product);
  }

  const count = await prisma.product.count();
  console.log(`Imported products: ${count}`);
}

main()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
