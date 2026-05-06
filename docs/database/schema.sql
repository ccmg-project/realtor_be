-- Realtor AI Copilot - MVP Database Schema
-- Database: PostgreSQL

CREATE TABLE tenants (
  id BIGSERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  slug VARCHAR(255) NOT NULL UNIQUE,
  status VARCHAR(50) NOT NULL DEFAULT 'active',
  logo_url TEXT,
  settings JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMP NULL
);

CREATE TABLE roles (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  code VARCHAR(100) NOT NULL,
  name VARCHAR(255) NOT NULL,
  description TEXT,
  is_system BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (tenant_id, code)
);

CREATE TABLE users (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  email VARCHAR(255) NOT NULL,
  phone VARCHAR(30),
  full_name VARCHAR(255) NOT NULL,
  password_hash TEXT NOT NULL,
  status VARCHAR(50) NOT NULL DEFAULT 'active',
  role_id BIGINT NULL REFERENCES roles(id) ON DELETE SET NULL,
  broker_settings JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMP NULL,
  UNIQUE (tenant_id, email)
);

CREATE TABLE user_sessions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  refresh_token_hash TEXT NOT NULL,
  device_info JSONB NOT NULL DEFAULT '{}'::jsonb,
  ip_address INET,
  user_agent TEXT,
  expires_at TIMESTAMP NOT NULL,
  revoked_at TIMESTAMP NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE permissions (
  id BIGSERIAL PRIMARY KEY,
  code VARCHAR(150) NOT NULL UNIQUE,
  resource VARCHAR(100) NOT NULL,
  action VARCHAR(50) NOT NULL,
  description TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE role_permissions (
  id BIGSERIAL PRIMARY KEY,
  role_id BIGINT NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_id BIGINT NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
  effect VARCHAR(20) NOT NULL DEFAULT 'allow',
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (role_id, permission_id)
);

CREATE TABLE policies (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  description TEXT,
  effect VARCHAR(20) NOT NULL DEFAULT 'allow',
  resource VARCHAR(100) NOT NULL,
  actions JSONB NOT NULL DEFAULT '[]'::jsonb,
  conditions JSONB NOT NULL DEFAULT '{}'::jsonb,
  target_type VARCHAR(50) NOT NULL,
  target_id BIGINT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMP NULL
);


CREATE TABLE audit_logs (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  actor_user_id BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100) NOT NULL,
  resource_id BIGINT NULL,
  before_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  after_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE listings (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  created_by BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  updated_by BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  owner_user_id BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  price NUMERIC(18,2) NOT NULL DEFAULT 0,
  area NUMERIC(18,2) NOT NULL DEFAULT 0,
  listing_type VARCHAR(50) NOT NULL,
  property_type VARCHAR(100) NOT NULL,
  status VARCHAR(50) NOT NULL DEFAULT 'draft',
  address_text TEXT,
  geo JSONB NOT NULL DEFAULT '{}'::jsonb,
  tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  attributes JSONB NOT NULL DEFAULT '{}'::jsonb,
  media JSONB NOT NULL DEFAULT '[]'::jsonb,
  source_type VARCHAR(50) NOT NULL DEFAULT 'manual',
  source_ref VARCHAR(255),
  view_count INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMP NULL
);

CREATE TABLE import_jobs (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  created_by BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  source_type VARCHAR(50) NOT NULL,
  file_url TEXT,
  status VARCHAR(50) NOT NULL DEFAULT 'pending',
  total_rows INT NOT NULL DEFAULT 0,
  success_rows INT NOT NULL DEFAULT 0,
  failed_rows INT NOT NULL DEFAULT 0,
  result_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  error_message TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE clients (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  broker_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  full_name VARCHAR(255) NOT NULL,
  phone VARCHAR(30),
  email VARCHAR(255),
  customer_type VARCHAR(50) NOT NULL DEFAULT 'buyer',
  goal_type VARCHAR(50) NOT NULL DEFAULT 'buy',
  budget_min NUMERIC(18,2),
  budget_max NUMERIC(18,2),
  status VARCHAR(50) NOT NULL DEFAULT 'new',
  summary TEXT,
  preference_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  interaction_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMP NULL
);

CREATE TABLE client_listings (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  client_id BIGINT NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
  listing_id BIGINT NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
  broker_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  message TEXT,
  status VARCHAR(50) NOT NULL DEFAULT 'sent',
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE chat_sessions (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  broker_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  client_id BIGINT NULL REFERENCES clients(id) ON DELETE SET NULL,
  title VARCHAR(255),
  status VARCHAR(50) NOT NULL DEFAULT 'active',
  summary_text TEXT,
  context_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE chat_messages (
  id BIGSERIAL PRIMARY KEY,
  session_id BIGINT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
  sender_type VARCHAR(50) NOT NULL,
  sender_user_id BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  message_type VARCHAR(50) NOT NULL DEFAULT 'text',
  content TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE search_queries (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  broker_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  client_id BIGINT NULL REFERENCES clients(id) ON DELETE SET NULL,
  session_id BIGINT NULL REFERENCES chat_sessions(id) ON DELETE SET NULL,
  query_text TEXT NOT NULL,
  parsed_filters JSONB NOT NULL DEFAULT '{}'::jsonb,
  intent VARCHAR(100),
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE search_feedback (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  search_query_id BIGINT NOT NULL REFERENCES search_queries(id) ON DELETE CASCADE,
  listing_id BIGINT NULL REFERENCES listings(id) ON DELETE SET NULL,
  feedback_type VARCHAR(50) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE activity_logs (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  user_id BIGINT NULL REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100) NOT NULL,
  resource_id BIGINT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE daily_stats (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  stat_date DATE NOT NULL,
  metric_key VARCHAR(100) NOT NULL,
  metric_value NUMERIC(18,2) NOT NULL DEFAULT 0,
  dimension_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (tenant_id, stat_date, metric_key)
);

CREATE TABLE sync_jobs (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  job_type VARCHAR(100) NOT NULL,
  source_table VARCHAR(100),
  target_index VARCHAR(100),
  status VARCHAR(50) NOT NULL DEFAULT 'pending',
  total_records INT NOT NULL DEFAULT 0,
  processed_records INT NOT NULL DEFAULT 0,
  failed_records INT NOT NULL DEFAULT 0,
  error_message TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Sample seed data
INSERT INTO tenants (name, slug, status, settings, created_at, updated_at)
VALUES
  ('Realtor Demo', 'realtor-demo', 'active', '{"branding":"blue"}'::jsonb, NOW(), NOW());

INSERT INTO roles (tenant_id, code, name, description, is_system, created_at, updated_at)
VALUES
  (NULL, 'SUPER_ADMIN', 'Super Admin', 'Toàn quyền quản trị hệ thống', TRUE, NOW(), NOW()),
  (1, 'TENANT_ADMIN', 'Tenant Admin', 'Quản trị tenant', TRUE, NOW(), NOW()),
  (1, 'BROKER', 'Broker', 'Môi giới sử dụng hệ thống', TRUE, NOW(), NOW());

INSERT INTO permissions (code, resource, action, description, created_at, updated_at)
VALUES
  ('tenant.read', 'tenant', 'read', 'Xem tenant', NOW(), NOW()),
  ('tenant.update', 'tenant', 'update', 'Cập nhật tenant', NOW(), NOW()),
  ('user.manage', 'user', 'manage', 'Quản lý user', NOW(), NOW()),
  ('role.manage', 'role', 'manage', 'Quản lý role', NOW(), NOW()),
  ('policy.manage', 'policy', 'manage', 'Quản lý policy', NOW(), NOW()),
  ('listing.create', 'listing', 'create', 'Tạo listing', NOW(), NOW()),
  ('listing.read', 'listing', 'read', 'Xem listing', NOW(), NOW()),
  ('listing.update', 'listing', 'update', 'Cập nhật listing', NOW(), NOW()),
  ('listing.delete', 'listing', 'delete', 'Xóa listing', NOW(), NOW()),
  ('client.create', 'client', 'create', 'Tạo khách hàng', NOW(), NOW()),
  ('client.read', 'client', 'read', 'Xem khách hàng', NOW(), NOW()),
  ('client.update', 'client', 'update', 'Cập nhật khách hàng', NOW(), NOW()),
  ('client.delete', 'client', 'delete', 'Xóa khách hàng', NOW(), NOW());

INSERT INTO users (tenant_id, email, phone, full_name, password_hash, status, role_id, broker_settings, created_at, updated_at)
VALUES
  (NULL, 'admin@realtor.ai', '0900000000', 'Super Admin', '$2b$10$samplehash', 'active', 1, '{}'::jsonb, NOW(), NOW()),
  (1, 'tenantadmin@realtor.ai', '0900000001', 'Tenant Admin', '$2b$10$samplehash', 'active', 2, '{}'::jsonb, NOW(), NOW()),
  (1, 'broker@realtor.ai', '0900000002', 'Broker A', '$2b$10$samplehash', 'active', 3, '{"display_name":"Broker A","working_status":"active"}'::jsonb, NOW(), NOW());

INSERT INTO role_permissions (role_id, permission_id, effect, created_at)
SELECT r.id, p.id, 'allow', NOW()
FROM roles r
JOIN permissions p ON (
  (r.code = 'SUPER_ADMIN') OR
  (r.code = 'TENANT_ADMIN' AND p.code IN ('tenant.read','tenant.update','user.manage','role.manage','policy.manage','listing.create','listing.read','listing.update','listing.delete','client.create','client.read','client.update','client.delete')) OR
  (r.code = 'BROKER' AND p.code IN ('listing.read','client.create','client.read','client.update'))
);

INSERT INTO policies (tenant_id, name, description, effect, resource, actions, conditions, target_type, target_id, created_at, updated_at)
VALUES
  (1, 'Broker chỉ đọc/sửa client của chính mình', 'Broker chỉ thao tác trên client thuộc quyền sở hữu của họ', 'allow', 'client', '["read","update"]'::jsonb, '{"scope":"own"}'::jsonb, 'role', 3, NOW(), NOW()),
  (1, 'Tenant admin CRUD listing trong tenant', 'Tenant admin được quản lý listing của tenant', 'allow', 'listing', '["create","read","update","delete"]'::jsonb, '{"scope":"tenant"}'::jsonb, 'role', 2, NOW(), NOW()),
  (NULL, 'Super admin quản lý role toàn hệ thống', 'Super admin có thể quản lý role và policy', 'allow', 'role', '["read","create","update","delete"]'::jsonb, '{"scope":"global"}'::jsonb, 'role', 1, NOW(), NOW()),
  (NULL, 'Chặn xóa role khỏi broker', 'Broker không được xóa role dưới mọi điều kiện', 'deny', 'role', '["delete"]'::jsonb, '{"scope":"global"}'::jsonb, 'role', 3, NOW(), NOW());

INSERT INTO listings (tenant_id, created_by, title, description, price, area, listing_type, property_type, status, address_text, geo, tags, attributes, media, source_type, source_ref, view_count, created_at, updated_at)
VALUES
  (1, 3, 'Căn hộ 2PN Thủ Đức', 'Căn hộ gần trường học, phù hợp gia đình trẻ', 3200000000, 72, 'sale', 'apartment', 'active', 'Thủ Đức, TP.HCM', '{"lat":10.8505,"lng":106.7694}'::jsonb, '["near_school","family"]'::jsonb, '{"bedrooms":2,"bathrooms":2,"legal_status":"so hong"}'::jsonb, '[{"url":"https://example.com/1.jpg","type":"image"}]'::jsonb, 'manual', 'LIST-001', 12, NOW(), NOW()),
  (1, 3, 'Nhà phố Quận 9', 'Nhà phố gần trung tâm, tiện kinh doanh', 8500000000, 120, 'sale', 'house', 'active', 'Quận 9, TP.HCM', '{"lat":10.8400,"lng":106.8000}'::jsonb, '["business","central"]'::jsonb, '{"bedrooms":4,"bathrooms":3,"legal_status":"so hong"}'::jsonb, '[{"url":"https://example.com/2.jpg","type":"image"}]'::jsonb, 'manual', 'LIST-002', 8, NOW(), NOW());

INSERT INTO clients (tenant_id, broker_user_id, full_name, phone, email, customer_type, goal_type, budget_min, budget_max, status, summary, preference_json, interaction_json, created_at, updated_at)
VALUES
  (1, 3, 'Nguyễn Văn A', '0911111111', 'a@example.com', 'buyer', 'buy', 2500000000, 3500000000, 'care', 'Khách ưu tiên căn hộ 2PN ở Thủ Đức', '{"area":"Thu Duc","property_type":"apartment","feature":"near school"}'::jsonb, '{"last_contact":"2026-05-02","touch_count":3}'::jsonb, NOW(), NOW());

INSERT INTO client_listings (tenant_id, client_id, listing_id, broker_user_id, message, status, created_at)
VALUES
  (1, 1, 1, 3, 'Gửi căn phù hợp ngân sách và gần trường học', 'sent', NOW());

INSERT INTO chat_sessions (tenant_id, broker_user_id, client_id, title, status, summary_text, context_json, created_at, updated_at)
VALUES
  (1, 3, 1, 'Tư vấn khách A', 'active', 'Khách quan tâm căn hộ 2PN ở Thủ Đức, ngân sách 3.5 tỷ.', '{"current_intent":"search_property","last_results":[1],"selected_listing":1}'::jsonb, NOW(), NOW());

INSERT INTO chat_messages (session_id, sender_type, sender_user_id, message_type, content, metadata, created_at)
VALUES
  (1, 'broker', 3, 'text', 'Khách đang cần căn hộ 2PN ở Thủ Đức, ngân sách 3.5 tỷ.', '{}'::jsonb, NOW()),
  (1, 'ai', NULL, 'text', 'Đã ghi nhận nhu cầu, tôi sẽ ưu tiên listing gần trường học và trong ngân sách.', '{}'::jsonb, NOW());

INSERT INTO search_queries (tenant_id, broker_user_id, client_id, session_id, query_text, parsed_filters, intent, created_at)
VALUES
  (1, 3, 1, 1, '3 tỷ Thủ Đức gần trường học', '{"price_max":3000000000,"district":"Thu Duc","near":"school"}'::jsonb, 'search_property', NOW());

INSERT INTO search_feedback (tenant_id, search_query_id, listing_id, feedback_type, created_at)
VALUES
  (1, 1, 1, 'click', NOW());

INSERT INTO activity_logs (tenant_id, user_id, action, resource_type, resource_id, metadata, created_at)
VALUES
  (1, 3, 'create', 'client', 1, '{"source":"manual"}'::jsonb, NOW()),
  (1, 3, 'send', 'listing', 1, '{"client_id":1}'::jsonb, NOW());

INSERT INTO daily_stats (tenant_id, stat_date, metric_key, metric_value, dimension_json, created_at, updated_at)
VALUES
  (1, CURRENT_DATE, 'search_count', 1, '{}'::jsonb, NOW(), NOW()),
  (1, CURRENT_DATE, 'active_user_count', 1, '{}'::jsonb, NOW(), NOW()),
  (1, CURRENT_DATE, 'listing_view_count', 12, '{}'::jsonb, NOW(), NOW());

INSERT INTO sync_jobs (tenant_id, job_type, source_table, target_index, status, total_records, processed_records, failed_records, error_message, created_at, updated_at)
VALUES
  (1, 'listing_sync', 'listings', 'listing_index', 'done', 2, 2, 0, NULL, NOW(), NOW());
