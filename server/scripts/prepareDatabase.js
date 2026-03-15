import fs from "fs";
import path from "path";
import dotenv from "dotenv";

dotenv.config();

function resolveSqliteFile(databaseUrl) {
  if (!databaseUrl || !databaseUrl.startsWith("file:")) {
    return null;
  }

  const rawPath = databaseUrl.slice("file:".length);

  if (!rawPath) {
    return null;
  }

  if (path.isAbsolute(rawPath)) {
    return rawPath;
  }

  return path.resolve(process.cwd(), "prisma", rawPath.replace(/^\.\//, ""));
}

const sqlitePath = resolveSqliteFile(process.env.DATABASE_URL);

if (!sqlitePath) {
  process.exit(0);
}

fs.mkdirSync(path.dirname(sqlitePath), { recursive: true });

if (!fs.existsSync(sqlitePath)) {
  fs.closeSync(fs.openSync(sqlitePath, "a"));
}
