-- =============================================================
-- 星拍 StarPick 寄拍平台 · 数据库结构定义
-- 目标数据库：MariaDB 10.11+，字符集 utf8mb4 / utf8mb4_unicode_ci
-- =============================================================
-- ⚠️  本文件已过期，请勿用于建库（v1 历史快照，2026-11-29 之前）
-- =============================================================
-- 后续新增「达人资料完善 / 日常照 / 收货地址 / 公告 / 审计日志」后，
-- 以下 DDL 未同步，已知缺失与偏差：
--
--   · 缺失新建表：
--       accounts_talentphoto        （日常照，≥6 张校验用）
--       accounts_shippingaddress    （收货地址）
--       accounts_ordercompletionlog （订单完成幂等记录）
--       ops_notice                  （公告）
--       ops_audit_log               （修改日志/审计）
--   · accounts_userprofile 缺失列：
--       height_cm / weight_kg / age / age_hidden / bust_cm / waist_cm / hip_cm
--       user_type / avatar_data / avatar_mime / avatar_sha256 / avatar_updated_at
--   · accounts_alipayaccount 字段反向漂移：
--       脚本里仍是 id_card，实际模型已删除 id_card 并新增 phone
--       （按本脚本建库会导致写入 phone 时报 Unknown column）
--
-- 【唯一权威建表方式】
--       cd backend
--       python manage.py migrate
--
-- 【如需一份与代码严格一致的 MariaDB DDL】
-- 在能连上 MariaDB 的环境先 migrate，再导出结构：
--       mysqldump -u <user> -p --no-data --skip-comments <dbname> > schema.sql
-- 或按迁移逐个查看：
--       python manage.py sqlmigrate accounts 0003
--       python manage.py sqlmigrate ops 0001
-- =============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `starpick`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
USE `starpick`;

-- -------------------------------------------------------------
-- 一、accounts 应用
-- -------------------------------------------------------------

-- 统一用户主表：role = talent达人 / merchant商家 / admin管理员
-- status = active正常 / restricted受限 / banned封禁
CREATE TABLE IF NOT EXISTS `accounts_user` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `password` VARCHAR(128) NOT NULL COMMENT '密码哈希（Django PBKDF2）',
  `last_login` DATETIME DEFAULT NULL,
  `is_superuser` TINYINT(1) NOT NULL DEFAULT 0,
  `username` VARCHAR(150) NOT NULL DEFAULT '',
  `first_name` VARCHAR(150) NOT NULL DEFAULT '',
  `last_name` VARCHAR(150) NOT NULL DEFAULT '',
  `email` VARCHAR(254) NOT NULL DEFAULT '' COMMENT '邮箱（AbstractUser 标准字段）',
  `is_staff` TINYINT(1) NOT NULL DEFAULT 0,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `date_joined` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
  `phone` VARCHAR(20) NOT NULL COMMENT '手机号，登录标识，唯一',
  `role` VARCHAR(16) NOT NULL DEFAULT 'talent' COMMENT '角色：talent达人 / merchant商家 / admin管理员',
  `level` TINYINT UNSIGNED NOT NULL DEFAULT 1 COMMENT '接单等级 1-9',
  `completed_orders` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '累计完成订单数，用于升级',
  `credit_score` SMALLINT UNSIGNED NOT NULL DEFAULT 100 COMMENT '信用分 0-1000',
  `status` VARCHAR(16) NOT NULL DEFAULT 'active' COMMENT '状态：active / restricted / banned',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_phone` (`phone`),
  UNIQUE KEY `uk_user_username` (`username`),
  KEY `idx_user_role_status` (`role`, `status`),
  KEY `idx_user_level_orders` (`level`, `completed_orders`),
  KEY `idx_user_created_at` (`created_at`),
  CONSTRAINT `chk_user_role` CHECK (`role` IN ('talent', 'merchant', 'admin')),
  CONSTRAINT `chk_user_status` CHECK (`status` IN ('active', 'restricted', 'banned')),
  CONSTRAINT `chk_user_level` CHECK (`level` BETWEEN 1 AND 9),
  CONSTRAINT `chk_user_credit` CHECK (`credit_score` BETWEEN 0 AND 1000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户主表';

-- AbstractUser 多对多关联表（Django 默认表名）
-- group_id / permission_id 指向 auth 系统表，由 `migrate` 创建的 auth_group / auth_permission 维护；
-- 这里不建立跨库外键，避免本脚本与 Django 系统表创建顺序冲突。
CREATE TABLE IF NOT EXISTS `accounts_user_groups` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `group_id` BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_group` (`user_id`, `group_id`),
  CONSTRAINT `fk_user_groups_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户-用户组多对多';

CREATE TABLE IF NOT EXISTS `accounts_user_user_permissions` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `permission_id` BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_permission` (`user_id`, `permission_id`),
  CONSTRAINT `fk_user_permissions_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户-权限多对多';

-- 补充：1-9 级配置表（无 ORM 模型，等级规则另见 apps/accounts/constants.py）
CREATE TABLE IF NOT EXISTS `accounts_userlevel` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `level` TINYINT UNSIGNED NOT NULL COMMENT '等级 1-9',
  `name` VARCHAR(32) NOT NULL COMMENT '新人/试用/熟练/骨干/资深/金牌/钻石/皇冠/殿堂',
  `min_orders` INT UNSIGNED NOT NULL,
  `max_orders` INT UNSIGNED DEFAULT NULL COMMENT 'NULL 表示无上限',
  `benefits` VARCHAR(255) NOT NULL DEFAULT '',
  `commission_bonus` DECIMAL(5,4) NOT NULL DEFAULT 0.0000 COMMENT '佣金加成，0.0600 表示 +6%',
  `daily_apply_limit` INT UNSIGNED DEFAULT NULL COMMENT 'NULL 表示不限次',
  `sort_order` TINYINT UNSIGNED NOT NULL DEFAULT 1,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_level` (`level`),
  CONSTRAINT `chk_userlevel_level` CHECK (`level` BETWEEN 1 AND 9),
  CONSTRAINT `chk_userlevel_bonus` CHECK (`commission_bonus` >= 0 AND `commission_bonus` <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='1-9 级配置（补充表）';

-- 达人资料 / 模卡
CREATE TABLE IF NOT EXISTS `accounts_userprofile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `nickname` VARCHAR(64) NOT NULL DEFAULT '',
  `avatar` VARCHAR(255) NOT NULL DEFAULT '',
  `gender` VARCHAR(10) NOT NULL DEFAULT 'unknown',
  `city` VARCHAR(64) NOT NULL DEFAULT '',
  `style` VARCHAR(128) NOT NULL DEFAULT '' COMMENT '风格标签',
  `follower_count` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '粉丝数',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_profile_user` (`user_id`),
  CONSTRAINT `fk_profile_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_profile_gender` CHECK (`gender` IN ('male', 'female', 'unknown'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户资料（模卡）';

-- 补充：商家资质（无 ORM 模型，演示用）
CREATE TABLE IF NOT EXISTS `accounts_merchantprofile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `company_name` VARCHAR(128) NOT NULL DEFAULT '',
  `license_no` VARCHAR(64) NOT NULL DEFAULT '',
  `contact` VARCHAR(64) NOT NULL DEFAULT '',
  `contact_phone` VARCHAR(20) NOT NULL DEFAULT '',
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_merchant_user` (`user_id`),
  CONSTRAINT `fk_merchant_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商家资质（补充表）';

-- 支付宝实名：提现前必须 status=verified；敏感字段加密存储
CREATE TABLE IF NOT EXISTS `accounts_alipayaccount` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `real_name` VARCHAR(64) NOT NULL COMMENT '支付宝真实姓名（加密）',
  `alipay_account` VARCHAR(128) NOT NULL COMMENT '支付宝账号（加密）',
  `id_card` VARCHAR(512) NOT NULL DEFAULT '' COMMENT '身份证号（加密）',
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT 'pending / verified / rejected',
  `verified_at` DATETIME DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_alipay_user` (`user_id`),
  KEY `idx_alipay_account` (`alipay_account`),
  KEY `idx_alipay_status` (`status`),
  CONSTRAINT `fk_alipay_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_alipay_status` CHECK (`status` IN ('pending', 'verified', 'rejected'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='支付宝实名账户';

-- 等级变更快照
CREATE TABLE IF NOT EXISTS `accounts_userlevelsnapshot` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `level` TINYINT UNSIGNED NOT NULL COMMENT '达到等级 1-9',
  `reached_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '达到时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_snapshot_user_reached` (`user_id`, `reached_at`),
  CONSTRAINT `fk_snapshot_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_snapshot_level` CHECK (`level` BETWEEN 1 AND 9)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='等级变更快照';

-- -------------------------------------------------------------
-- 二、tasks 应用
-- type = ship寄拍 / gift赠拍
-- task status = draft / pending_review / recruiting / closed
-- apply status = pending / accepted / rejected
-- order status = applied → selected → shipped → shooting → submitted → returning → completed
-- -------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `tasks_task` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT '发布商家 user_id',
  `title` VARCHAR(200) NOT NULL,
  `category` VARCHAR(64) NOT NULL,
  `type` VARCHAR(16) NOT NULL DEFAULT 'ship' COMMENT 'ship寄拍 / gift赠拍',
  `commission` DECIMAL(10,2) NOT NULL COMMENT '单笔佣金（元）',
  `quantity` INT UNSIGNED NOT NULL DEFAULT 1 COMMENT '招募人数',
  `deadline` DATETIME NOT NULL COMMENT '报名截止时间',
  `requirement` TEXT NOT NULL,
  `images` LONGTEXT COMMENT '商品图 URL 数组（JSON 文本，对应 Django JSONField）',
  `max_applicants` INT UNSIGNED NOT NULL DEFAULT 50 COMMENT '最多报名人数',
  `status` VARCHAR(32) NOT NULL DEFAULT 'pending_review',
  `reviewed_at` DATETIME DEFAULT NULL,
  `review_note` TEXT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_task_category` (`category`),
  KEY `idx_task_type` (`type`),
  KEY `idx_task_status_created` (`status`, `created_at`),
  KEY `idx_task_category_status` (`category`, `status`),
  CONSTRAINT `fk_task_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_task_type` CHECK (`type` IN ('ship', 'gift')),
  CONSTRAINT `chk_task_status` CHECK (`status` IN ('draft', 'pending_review', 'recruiting', 'closed')),
  CONSTRAINT `chk_task_commission` CHECK (`commission` >= 0),
  CONSTRAINT `chk_task_quantity` CHECK (`quantity` >= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='寄拍任务主表';

CREATE TABLE IF NOT EXISTS `tasks_taskapplication` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `task_id` BIGINT UNSIGNED NOT NULL,
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT '报名达人 user_id',
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT 'pending / accepted / rejected',
  `note` TEXT NOT NULL COMMENT '报名备注',
  `applied_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `decided_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_application_task_user` (`task_id`, `user_id`),
  KEY `idx_application_status_applied` (`status`, `applied_at`),
  KEY `idx_application_user_applied` (`user_id`, `applied_at`),
  CONSTRAINT `fk_application_task` FOREIGN KEY (`task_id`) REFERENCES `tasks_task` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_application_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_application_status` CHECK (`status` IN ('pending', 'accepted', 'rejected'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='任务报名记录';

CREATE TABLE IF NOT EXISTS `tasks_order` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `task_id` BIGINT UNSIGNED NOT NULL,
  `talent_id` BIGINT UNSIGNED NOT NULL COMMENT '接单达人 user_id',
  `application_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '来源报名（一对一）',
  `status` VARCHAR(16) NOT NULL DEFAULT 'applied' COMMENT 'applied/selected/shipped/shooting/submitted/returning/completed',
  `ship_no` VARCHAR(128) NOT NULL DEFAULT '' COMMENT '商家发货单号',
  `ship_company` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '发货快递公司',
  `return_no` VARCHAR(128) NOT NULL DEFAULT '' COMMENT '达人寄回单号',
  `submitted_images` LONGTEXT COMMENT '提交成片 URL 数组（JSON 文本）',
  `note` TEXT NOT NULL,
  `submitted_at` DATETIME DEFAULT NULL,
  `completed_at` DATETIME DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_order_application` (`application_id`) COMMENT 'OneToOneField：一个报名仅生成一个订单',
  KEY `idx_order_status_created` (`status`, `created_at`),
  KEY `idx_order_talent_created` (`talent_id`, `created_at`),
  KEY `idx_order_task_status` (`task_id`, `status`),
  CONSTRAINT `fk_order_task` FOREIGN KEY (`task_id`) REFERENCES `tasks_task` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_order_talent` FOREIGN KEY (`talent_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_order_application` FOREIGN KEY (`application_id`) REFERENCES `tasks_taskapplication` (`id`) ON DELETE SET NULL,
  CONSTRAINT `chk_order_status` CHECK (`status` IN ('applied','selected','shipped','shooting','submitted','returning','completed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='履约订单';

CREATE TABLE IF NOT EXISTS `tasks_ordertimeline` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NOT NULL,
  `from_status` VARCHAR(16) NOT NULL DEFAULT '' COMMENT '原状态，首次流转为空串',
  `to_status` VARCHAR(16) NOT NULL,
  `operator_id` BIGINT UNSIGNED DEFAULT NULL,
  `note` TEXT NOT NULL COMMENT '操作说明',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_timeline_order_created` (`order_id`, `created_at`),
  CONSTRAINT `fk_timeline_order` FOREIGN KEY (`order_id`) REFERENCES `tasks_order` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_timeline_status` CHECK (`to_status` IN ('applied','selected','shipped','shooting','submitted','returning','completed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单状态流转留痕';

-- -------------------------------------------------------------
-- 三、community 应用
-- category = recommend / fashion / beauty / accessory / experience
-- visibility = public / private；content_status = pending / approved / rejected
-- -------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `community_post` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `order_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '关联订单，自动发帖时有值',
  `title` VARCHAR(200) NOT NULL,
  `content` TEXT NOT NULL,
  `images` LONGTEXT COMMENT '图片 URL 数组（JSON 文本）',
  `category` VARCHAR(32) NOT NULL DEFAULT 'recommend',
  `visibility` VARCHAR(16) NOT NULL DEFAULT 'public',
  `is_auto` TINYINT(1) NOT NULL DEFAULT 0,
  `content_status` VARCHAR(16) NOT NULL DEFAULT 'approved',
  `like_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `comment_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_cpost_cat_vis_created` (`category`, `visibility`, `created_at`),
  KEY `idx_cpost_user_created` (`user_id`, `created_at`),
  KEY `idx_cpost_order` (`order_id`),
  CONSTRAINT `fk_post_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_post_order` FOREIGN KEY (`order_id`) REFERENCES `tasks_order` (`id`) ON DELETE SET NULL,
  CONSTRAINT `chk_post_category` CHECK (`category` IN ('recommend','fashion','beauty','accessory','experience')),
  CONSTRAINT `chk_post_visibility` CHECK (`visibility` IN ('public','private')),
  CONSTRAINT `chk_post_content_status` CHECK (`content_status` IN ('pending','approved','rejected'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='社区帖子';

CREATE TABLE IF NOT EXISTS `community_comment` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id` BIGINT UNSIGNED NOT NULL,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `parent_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '父评论，支持楼中楼',
  `content` TEXT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_ccomment_post_created` (`post_id`, `created_at`),
  KEY `idx_ccomment_user` (`user_id`),
  CONSTRAINT `fk_comment_post` FOREIGN KEY (`post_id`) REFERENCES `community_post` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_comment_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_comment_parent` FOREIGN KEY (`parent_id`) REFERENCES `community_comment` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='社区评论';

CREATE TABLE IF NOT EXISTS `community_like` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id` BIGINT UNSIGNED NOT NULL,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_clike_post_user` (`post_id`, `user_id`),
  CONSTRAINT `fk_like_post` FOREIGN KEY (`post_id`) REFERENCES `community_post` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_like_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='社区点赞';

-- -------------------------------------------------------------
-- 四、wallet 应用
-- transaction type = commission_in / withdraw / platform_fee / refund
-- withdrawal status = pending / approved / rejected / paid
-- -------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `wallet_wallet` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `balance` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '可用余额（元）',
  `frozen` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '冻结金额（元）',
  `total_income` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '累计收入（元）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_wallet_user` (`user_id`),
  CONSTRAINT `fk_wallet_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_wallet_balance` CHECK (`balance` >= 0),
  CONSTRAINT `chk_wallet_frozen` CHECK (`frozen` >= 0),
  CONSTRAINT `chk_wallet_income` CHECK (`total_income` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户钱包';

CREATE TABLE IF NOT EXISTS `wallet_transaction` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `wallet_id` BIGINT UNSIGNED NOT NULL,
  `type` VARCHAR(32) NOT NULL COMMENT 'commission_in/withdraw/platform_fee/refund',
  `amount` DECIMAL(12,2) NOT NULL COMMENT '变动金额，收入为正、支出为负',
  `balance_after` DECIMAL(12,2) NOT NULL COMMENT '变动后余额',
  `description` VARCHAR(255) NOT NULL DEFAULT '',
  `order_id` VARCHAR(64) DEFAULT NULL COMMENT '关联订单ID（字符串）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_wallet_txn_created` (`wallet_id`, `created_at`),
  KEY `idx_transaction_type` (`type`),
  KEY `idx_transaction_order` (`order_id`),
  CONSTRAINT `fk_transaction_wallet` FOREIGN KEY (`wallet_id`) REFERENCES `wallet_wallet` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_transaction_type` CHECK (`type` IN ('commission_in','withdraw','platform_fee','refund'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='资金流水';

CREATE TABLE IF NOT EXISTS `wallet_withdrawal` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `amount` DECIMAL(12,2) NOT NULL COMMENT '提现金额（元）',
  `alipay_real_name` VARCHAR(64) NOT NULL COMMENT '支付宝实名',
  `alipay_account` VARCHAR(128) NOT NULL COMMENT '支付宝账号',
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT 'pending/approved/rejected/paid',
  `handled_at` DATETIME DEFAULT NULL COMMENT '审核/处理时间',
  `note` TEXT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_wallet_withdraw_user_status` (`user_id`, `status`),
  CONSTRAINT `fk_withdrawal_user` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_withdrawal_amount` CHECK (`amount` > 0),
  CONSTRAINT `chk_withdrawal_status` CHECK (`status` IN ('pending','approved','rejected','paid'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='提现申请';

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================
-- 表清单（18 张，含 2 张 Django AbstractUser 多对多关联表）
-- accounts: user / user_groups / user_user_permissions / userlevel* /
--           userprofile / merchantprofile* / alipayaccount / userlevelsnapshot
-- tasks:    task / taskapplication / order / ordertimeline
-- community:post / comment / like
-- wallet:   wallet / transaction / withdrawal
-- * 为无 Django ORM 模型的补充表
-- =============================================================
