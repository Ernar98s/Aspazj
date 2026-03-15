import { ProductRepository } from "../repositories/productRepository.js";

const productRepository = new ProductRepository();

const sortMap = {
  price_asc: { price: "asc" },
  price_desc: { price: "desc" },
};

function normalizeProduct(product) {
  return {
    ...product,
    price: Number(product.price),
  };
}

export class ProductService {
  async getProducts({ search = "", category = "", sort = "", page = 1, limit = 12 }) {
    const safePage = Math.max(Number(page) || 1, 1);
    const safeLimit = Math.min(Math.max(Number(limit) || 12, 1), 100);
    const skip = (safePage - 1) * safeLimit;
    const orderBy = sortMap[sort] || { createdAt: "desc" };

    const { items, total } = await productRepository.findMany({
      skip,
      take: safeLimit,
      search: search.trim(),
      category: category.trim(),
      orderBy,
    });

    return {
      items: items.map(normalizeProduct),
      meta: {
        page: safePage,
        limit: safeLimit,
        total,
        totalPages: Math.max(Math.ceil(total / safeLimit), 1),
      },
    };
  }

  async getProductById(id) {
    const product = await productRepository.findById(Number(id));
    if (!product) {
      const error = new Error("Product not found");
      error.statusCode = 404;
      throw error;
    }

    return normalizeProduct(product);
  }

  async getCategories() {
    return productRepository.findCategories();
  }

  async getProductsForOrder(ids) {
    return productRepository.findManyByIds(ids);
  }
}
