import { prisma } from "../lib/prisma.js";

export class ProductRepository {
  async findMany({ skip, take, search, category, orderBy }) {
    const where = {
      ...(search
        ? {
            title: {
              contains: search,
            },
          }
        : {}),
      ...(category ? { category } : {}),
    };

    const [items, total] = await Promise.all([
      prisma.product.findMany({
        where,
        skip,
        take,
        orderBy,
      }),
      prisma.product.count({ where }),
    ]);

    return { items, total };
  }

  async findById(id) {
    return prisma.product.findUnique({
      where: { id },
    });
  }

  async findCategories() {
    const rows = await prisma.product.findMany({
      distinct: ["category"],
      select: {
        category: true,
      },
      orderBy: {
        category: "asc",
      },
    });

    return rows.map((row) => row.category);
  }

  async findManyByIds(ids) {
    return prisma.product.findMany({
      where: {
        id: {
          in: ids,
        },
      },
    });
  }
}
