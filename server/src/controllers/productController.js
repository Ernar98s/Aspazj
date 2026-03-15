import { ProductService } from "../services/productService.js";
import { createSuccessResponse } from "../utils/apiResponse.js";

const productService = new ProductService();

export class ProductController {
  async list(req, res) {
    const result = await productService.getProducts(req.query);
    res.json(createSuccessResponse(result.items, result.meta));
  }

  async getById(req, res) {
    const product = await productService.getProductById(req.params.id);
    res.json(createSuccessResponse(product));
  }

  async getCategories(req, res) {
    const categories = await productService.getCategories();
    res.json(createSuccessResponse(categories));
  }
}
