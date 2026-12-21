USE glowup_portfolio_v2;
INSERT INTO categories(name) VALUES ('Skincare'),('Makeup'),('Haircare'),('Body Care');
INSERT INTO products(name,category_id,description,image_url) VALUES
('Hydrating Glow Serum',1,'Lightweight hydration serum.','https://images.unsplash.com/photo-1608248543803-ba4f8c70ae0b?w=900'),
('Velvet Matte Lipstick',2,'Comfortable matte lipstick.','https://images.unsplash.com/photo-1586495777744-4413f21062fa?w=900'),
('Nourish Hair Mask',3,'Weekly hair treatment.','https://images.unsplash.com/photo-1608248543803-ba4f8c70ae0b?w=900'),
('Silky Body Lotion',4,'Daily body moisturiser.','https://images.unsplash.com/photo-1608248543803-ba4f8c70ae0b?w=900');
INSERT INTO product_variants(product_id,variant_name,sku,price) VALUES
(1,'30 ml','SER-30',420),(1,'50 ml','SER-50',590),
(2,'Rose Nude','LIP-ROSE',290),(2,'Classic Red','LIP-RED',290),
(3,'250 g','HAIR-250',350),(4,'400 ml','BODY-400',260);
INSERT INTO inventory_batches(variant_id,batch_number,quantity,expiry_date) VALUES
(1,'SER-A01',10,DATE_ADD(CURDATE(),INTERVAL 180 DAY)),
(2,'SER-B01',8,DATE_ADD(CURDATE(),INTERVAL 240 DAY)),
(3,'LIP-R01',15,DATE_ADD(CURDATE(),INTERVAL 365 DAY)),
(4,'LIP-C01',12,DATE_ADD(CURDATE(),INTERVAL 300 DAY)),
(5,'HAIR-A01',12,DATE_ADD(CURDATE(),INTERVAL 150 DAY)),
(6,'BODY-A01',20,DATE_ADD(CURDATE(),INTERVAL 200 DAY));
INSERT INTO stock_movements(batch_id,movement_type,quantity,reference)
SELECT id,'RECEIPT',quantity,'Opening stock' FROM inventory_batches;
INSERT INTO suppliers(name,email,phone) VALUES
('Beauty Wholesale Co.','supplier@example.test','01000000000'),
('Cosmetics Supply Hub','supply@example.test','01000000001');
INSERT INTO promo_codes(code,discount_percent,start_date,end_date,usage_limit)
VALUES('GLOW10',10,CURDATE(),DATE_ADD(CURDATE(),INTERVAL 365 DAY),100);
