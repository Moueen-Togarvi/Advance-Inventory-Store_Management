import { PrismaClient, UserRole } from '@prisma/client';
import { createHmac } from 'node:crypto';

const prisma = new PrismaClient();
const authSecret = process.env.AUTH_SECRET ?? 'development-only-change-me';
const hash = (value: string) => createHmac('sha256', authSecret).update(value).digest('hex');

async function main() {
  const admin = await prisma.user.upsert({ where: { email: 'admin@stockpilot.local' }, update: {}, create: { email: 'admin@stockpilot.local', name: 'Store Admin', role: UserRole.ADMIN, passwordHash: hash('Admin123!') } });
  await prisma.user.upsert({ where: { email: 'staff@stockpilot.local' }, update: {}, create: { email: 'staff@stockpilot.local', name: 'Store Staff', role: UserRole.STAFF, passwordHash: hash('Staff123!') } });
  const products = [
    ['Premium Basmati Rice 5kg', 'RIC-005', 4, 1400, 1850],
    ['Cooking Oil 1L', 'OIL-001', 7, 480, 620],
    ['Mineral Water 1.5L', 'WAT-015', 84, 70, 110],
    ['Black Tea 900g', 'TEA-900', 42, 800, 1090]
  ] as const;
  for (const [name, sku, quantity, costPrice, sellingPrice] of products) {
    await prisma.product.upsert({ where: { sku }, update: { quantity, costPrice, sellingPrice }, create: { name, sku, quantity, costPrice, sellingPrice } });
  }
  await prisma.supplier.upsert({ where: { id: 'seed-supplier' }, update: {}, create: { id: 'seed-supplier', name: 'Demo Wholesale Supplier', contact: '0300-0000000' } });
  await prisma.customer.upsert({ where: { id: 'seed-customer' }, update: {}, create: { id: 'seed-customer', name: 'Demo Credit Customer', contact: '0311-0000000', creditLimit: 50000 } });
  console.log(`Seeded ${admin.email} and ${products.length} products`);
}

main().finally(() => prisma.$disconnect());
