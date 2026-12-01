-- =============================================================
-- 星拍 StarPick 寄拍平台 · 演示数据（DEMO DATA）
-- ！！！本文件全部数据均为虚构演示数据，不包含真实个人信息！！！
-- ！！！生产环境严禁执行本脚本！！！
-- 依赖：database/schema.sql（若数据库由 Django migrate 创建，请跳过第 1 节
--      等级配置与第 2 节的商家资质小节——这两张表无 ORM 模型，等级规则
--      已内置于 backend/apps/accounts/constants.py）
-- 列名与状态值已与 backend/apps/*/models.py 及 constants.py 对齐。
-- 密码：普通账号 Demo@123456 / 管理员 Admin@123456（有效 Django PBKDF2 哈希）
-- 幂等性：INSERT IGNORE + 固定主键，重复执行不产生重复数据
-- =============================================================

-- =============================================================
-- ⚠️  本演示数据文件基于 v1 表结构，已知偏差（2026-11-29 之后）：
--   · accounts_alipayaccount 已无 id_card 列，新增 phone 列（本文件已修正）
--   · 缺 accounts_talentphoto / accounts_shippingaddress /
--     accounts_ordercompletionlog / ops_notice / ops_audit_log 的演示数据
--   · 缺 accounts_userprofile 的新增资料列（身高/体重/年龄/三围/用户类型/头像）
-- 建议：先 `python manage.py migrate`，再用管理命令
--       python manage.py seed_catalog --reset
--       生成商品与图片；公告可通过管理端创建。
-- =============================================================

SET NAMES utf8mb4;
USE `starpick`;
SET FOREIGN_KEY_CHECKS = 0;

-- -------------------------------------------------------------
-- 1. 1-9 级配置（补充表；阈值 0/5/15/30/50/80/120/180/260，加成 0~18%）
--    若数据库由 Django migrate 创建，请跳过本节。
-- -------------------------------------------------------------
INSERT IGNORE INTO `accounts_userlevel`
  (`id`, `level`, `name`, `min_orders`, `max_orders`, `benefits`, `commission_bonus`, `daily_apply_limit`, `sort_order`)
VALUES
  (1, 1, '新人',   0,   4,   '基础报名，每日最多 3 次',       0.0000, 3,   1),
  (2, 2, '试用',   5,   14,  '每日报名 5 次，可接普通任务',   0.0200, 5,   2),
  (3, 3, '熟练',   15,  29,  '每日报名 8 次，开放中等佣金任务',0.0400, 8,   3),
  (4, 4, '骨干',   30,  49,  '报名不限次，优先派单',          0.0600, NULL, 4),
  (5, 5, '资深',   50,  79,  '专属任务池，优先结算',          0.0800, NULL, 5),
  (6, 6, '金牌',   80,  119, '高佣金任务优先邀约',            0.1000, NULL, 6),
  (7, 7, '钻石',   120, 179, '商家定向邀约，专属客服',        0.1200, NULL, 7),
  (8, 8, '皇冠',   180, 259, '任务内测资格，主页推荐',        0.1500, NULL, 8),
  (9, 9, '殿堂',   260, NULL, '全站最高优先级，联合活动共创', 0.1800, NULL, 9);

-- -------------------------------------------------------------
-- 2. 演示用户（role: talent达人 / merchant商家 / admin管理员）
-- -------------------------------------------------------------
INSERT IGNORE INTO `accounts_user`
  (`id`, `password`, `is_superuser`, `is_staff`, `username`, `phone`, `role`, `level`, `completed_orders`, `credit_score`, `status`, `date_joined`)
VALUES
  (1, 'pbkdf2_sha256$600000$4a1a40bb0bd1241df0c678$E3bOjntEyL+OauGcpbhyi/rwY1Pk4FnQk8Ukk/PIuM4=', 1, 1, 'admin',            '13800000000', 'admin',    1, 0,  100, 'active', '2026-01-05 09:00:00'),
  (2, 'pbkdf2_sha256$600000$f63c66b4c16e9897122c0e$Xfvn9Tf2XmLRO9Fym4JsLFU0lqMsAf973+1LCiDTKQY=', 0, 0, 'merchant_yanyu',   '13900000001', 'merchant', 1, 0,  100, 'active', '2026-02-12 10:30:00'),
  (3, 'pbkdf2_sha256$600000$f63c66b4c16e9897122c0e$Xfvn9Tf2XmLRO9Fym4JsLFU0lqMsAf973+1LCiDTKQY=', 0, 0, 'merchant_starpick', '13900000002', 'merchant', 1, 0,  100, 'active', '2026-03-01 14:20:00'),
  (4, 'pbkdf2_sha256$600000$f63c66b4c16e9897122c0e$Xfvn9Tf2XmLRO9Fym4JsLFU0lqMsAf973+1LCiDTKQY=', 0, 0, 'yingtao',          '13700000001', 'talent',   3, 28, 98,  'active', '2026-03-15 11:05:00'),
  (5, 'pbkdf2_sha256$600000$f63c66b4c16e9897122c0e$Xfvn9Tf2XmLRO9Fym4JsLFU0lqMsAf973+1LCiDTKQY=', 0, 0, 'tianxin',          '13700000002', 'talent',   5, 62, 100, 'active', '2026-04-02 16:40:00'),
  (6, 'pbkdf2_sha256$600000$f63c66b4c16e9897122c0e$Xfvn9Tf2XmLRO9Fym4JsLFU0lqMsAf973+1LCiDTKQY=', 0, 0, 'xingqiu',          '13700000003', 'talent',   2, 9,  95,  'active', '2026-05-20 09:15:00');

-- 达人资料（昵称与原型一致）
INSERT IGNORE INTO `accounts_userprofile`
  (`id`, `user_id`, `nickname`, `avatar`, `gender`, `city`, `style`, `follower_count`)
VALUES
  (1, 4, '樱桃小丸子', 'https://cdn.example.com/demo/avatar_cherry.png',  'female', '杭州', '穿搭测评｜显瘦搭配', 12800),
  (2, 5, '甜心小柚子', 'https://cdn.example.com/demo/avatar_pomelo.png',  'female', '上海', '美妆护肤｜真实空瓶', 25600),
  (3, 6, '星球漫游者', 'https://cdn.example.com/demo/avatar_planet.png',  'male',   '成都', '家居数码｜好物分享', 3200);

-- 商家资质（补充表，演示用；若由 Django migrate 建库请跳过本节）
INSERT IGNORE INTO `accounts_merchantprofile`
  (`id`, `user_id`, `company_name`, `license_no`, `contact`, `contact_phone`, `status`)
VALUES
  (1, 2, '烟雨楼台服饰旗舰店', 'DEMO-LICENSE-20260212-001', '陈经理', '13900000001', 'approved'),
  (2, 3, '星拍美妆官方店',     'DEMO-LICENSE-20260301-002', '林主管', '13900000002', 'approved');

-- 支付宝实名（虚构示例）
INSERT IGNORE INTO `accounts_alipayaccount`
  (`id`, `user_id`, `real_name`, `alipay_account`, `phone`, `status`, `verified_at`)
VALUES
  (1, 4, '示例姓名A', 'demo_cherry@example.com', '13800008001', 'verified', '2026-03-16 10:00:00'),
  (2, 5, '示例姓名B', 'demo_pomelo@example.com', '13900008002', 'verified', '2026-04-03 09:30:00'),
  (3, 6, '示例姓名C', 'demo_planet@example.com', 'DEMO-ID-510100-0003', 'pending',  NULL);

-- 等级快照
INSERT IGNORE INTO `accounts_userlevelsnapshot`
  (`id`, `user_id`, `level`, `reached_at`)
VALUES
  (1, 4, 2, '2026-06-01 10:00:00'),
  (2, 4, 3, '2026-09-18 10:00:00'),
  (3, 5, 5, '2026-10-22 10:00:00');

-- -------------------------------------------------------------
-- 3. 演示任务（type: ship寄拍 / gift赠拍；category 使用 ORM 枚举值）
-- -------------------------------------------------------------
INSERT IGNORE INTO `tasks_task`
  (`id`, `user_id`, `title`, `category`, `type`, `commission`, `quantity`, `deadline`, `requirement`, `images`, `max_applicants`, `status`, `reviewed_at`, `review_note`)
VALUES
  (1, 2, '春季新款连衣裙上身实测', 'fashion',    'ship', 88.00,  5, '2026-12-15 23:59:59', '身高 160-170，拍摄 5 张上身图 + 1 段 15 秒视频，真实评价不少于 50 字。', '["https://cdn.example.com/demo/task_dress_1.jpg"]',  50, 'recruiting',    '2026-11-18 10:00:00', '审核通过'),
  (2, 3, '国货精华水光肌体验官',   'beauty',     'ship', 120.00, 3, '2026-12-20 23:59:59', '需完成 14 天使用记录，提交前后对比图与真实肤感评价。',                     '["https://cdn.example.com/demo/task_serum_1.jpg"]',  50, 'recruiting',    '2026-11-19 10:00:00', '审核通过'),
  (3, 2, '冬季羊绒围巾赠拍',       'fashion',    'gift', 60.00,  10, '2026-12-10 23:59:59', '收到围巾后 3 天内拍摄 3 张场景图，无需寄回。',                             '["https://cdn.example.com/demo/task_scarf_1.jpg"]',  50, 'recruiting',    '2026-11-19 11:00:00', '审核通过'),
  (4, 3, '新品口红礼盒试用',       'beauty',     'gift', 45.00,  8, '2026-12-25 23:59:59', '拍摄试色图与礼盒开箱，需标注「演示体验」字样。',                           '["https://cdn.example.com/demo/task_lipstick_1.jpg"]',50, 'pending_review', NULL,                  ''),
  (5, 2, '家居四件套实拍（已结束）','experience', 'ship', 99.00,  4, '2026-11-20 23:59:59', '床品铺陈实拍，含细节特写，完成后已结算。',                                 '["https://cdn.example.com/demo/task_bedding_1.jpg"]', 50, 'closed',        '2026-10-30 10:00:00', '演示：已结束');

-- 报名记录（status: pending / accepted / rejected）
INSERT IGNORE INTO `tasks_taskapplication`
  (`id`, `task_id`, `user_id`, `status`, `note`, `applied_at`, `decided_at`)
VALUES
  (1, 1, 4, 'accepted', 'Lv3 熟练达人，服饰类目经验充足。',        '2026-11-20 10:12:00', '2026-11-20 15:30:00'),
  (2, 1, 6, 'pending',  '新人报名，希望获得试用机会。',            '2026-11-21 09:05:00', NULL),
  (3, 2, 5, 'accepted', '美妆垂类，62 单 Lv5，可提供对比图。',      '2026-11-22 11:20:00', '2026-11-22 17:00:00'),
  (4, 3, 6, 'accepted', '可拍摄冬季户外场景。',                    '2026-11-23 14:45:00', '2026-11-23 18:10:00'),
  (5, 5, 4, 'accepted', '已完成并结算（演示）。',                  '2026-11-01 08:30:00', '2026-11-01 12:00:00');

-- 履约订单（状态：applied → selected → shipped → shooting → submitted → returning → completed）
INSERT IGNORE INTO `tasks_order`
  (`id`, `task_id`, `talent_id`, `application_id`, `status`, `ship_no`, `ship_company`, `return_no`, `submitted_images`, `note`, `submitted_at`, `completed_at`)
VALUES
  (1, 1, 4, 1, 'selected',  'DEMO-SF-20261121001', '演示快递', '',   '[]', '演示：已派单，等待发货', NULL, NULL),
  (2, 2, 5, 3, 'shipped',   'DEMO-SF-20261123002', '演示快递', '',   '[]', '演示：商家已发货', NULL, NULL),
  (3, 3, 6, 4, 'submitted', 'DEMO-YT-20261124003', '演示快递', '',   '["https://cdn.example.com/demo/shot_scarf_1.jpg"]', '演示：已提交成片，待审核', '2026-11-26 16:20:00', NULL),
  (4, 5, 4, 5, 'completed', 'DEMO-SF-20261102004', '演示快递', 'DEMO-YT-20261105004', '["https://cdn.example.com/demo/shot_bedding_1.jpg","https://cdn.example.com/demo/shot_bedding_2.jpg"]', '演示：审核通过并已结算', '2026-11-04 18:00:00', '2026-11-06 10:00:00'),
  (5, 1, 6, 2, 'shooting',  'DEMO-SF-20261125005', '演示快递', '',   '["https://cdn.example.com/demo/shot_dress_1.jpg"]', '演示：拍摄中', '2026-11-27 20:15:00', NULL);

-- 订单流转留痕（以订单 4 为例，完整七步）
INSERT IGNORE INTO `tasks_ordertimeline`
  (`id`, `order_id`, `from_status`, `to_status`, `operator_id`, `note`)
VALUES
  (1, 4, '',          'applied',   4, '达人报名成功'),
  (2, 4, 'applied',   'selected',  2, '商家审核通过并派单'),
  (3, 4, 'selected',  'shipped',   2, '商家已发货，单号 DEMO-SF-20261102004'),
  (4, 4, 'shipped',   'shooting',  4, '达人开始拍摄'),
  (5, 4, 'shooting',  'submitted', 4, '达人提交成片'),
  (6, 4, 'submitted', 'returning', 2, '审核通过，等待寄回'),
  (7, 4, 'returning', 'completed', 2, '确认收货，订单完成并结算（演示）');

-- -------------------------------------------------------------
-- 4. 社区演示帖子（category: recommend/fashion/beauty/accessory/experience）
-- -------------------------------------------------------------
INSERT IGNORE INTO `community_post`
  (`id`, `user_id`, `order_id`, `title`, `content`, `images`, `category`, `visibility`, `is_auto`, `content_status`, `like_count`, `comment_count`)
VALUES
  (1, 4, 4, '春季连衣裙上身实测｜显瘦又显白',
   '演示评价：面料垂感很好，版型对微胖很友好，搭配白色外套就很好看。本次为星拍 StarPick 寄拍体验，内容仅作演示。',
   '["https://cdn.example.com/demo/post_dress_1.jpg"]', 'fashion',   'public', 1, 'approved', 2, 2),
  (2, 5, NULL, '空瓶记｜这瓶精华真的能提亮吗',
   '演示评价：连续使用两周，熬夜后的暗沉有改善，质地清爽不黏腻。星拍平台体验分享，数据均为演示。',
   '["https://cdn.example.com/demo/post_serum_1.jpg"]', 'beauty',    'public', 0, 'approved', 1, 1),
  (3, 6, NULL, '卧室改造｜四件套选购小经验',
   '演示内容：纯棉磨毛面料亲肤透气，颜色耐看。分享给同样喜欢简约风的朋友，所有图片均为演示素材。',
   '["https://cdn.example.com/demo/post_bedding_1.jpg"]','experience','public', 0, 'approved', 2, 0);

-- 评论（parent_id 非空表示楼中楼）
INSERT IGNORE INTO `community_comment`
  (`id`, `post_id`, `user_id`, `parent_id`, `content`)
VALUES
  (1, 1, 5, NULL, '演示评论：这条裙子链接在哪里呀？'),
  (2, 1, 4, 1,    '演示回复：在星拍任务详情里可以看到同款哦～'),
  (3, 2, 4, NULL, '演示评论：已经开始种草了。');

-- 点赞（联合唯一防重复）
INSERT IGNORE INTO `community_like` (`id`, `post_id`, `user_id`) VALUES
  (1, 1, 5), (2, 1, 6), (3, 2, 4), (4, 3, 4), (5, 3, 5);

-- -------------------------------------------------------------
-- 5. 钱包与资金流水（金额均为演示数值）
-- -------------------------------------------------------------
INSERT IGNORE INTO `wallet_wallet`
  (`id`, `user_id`, `balance`, `frozen`, `total_income`)
VALUES
  (1, 4, 1288.00, 0.00, 3560.00),
  (2, 5, 980.50,  0.00, 2890.00),
  (3, 6, 320.00,  0.00, 640.00);

-- 提现状态: pending / approved / rejected / paid
INSERT IGNORE INTO `wallet_withdrawal`
  (`id`, `user_id`, `amount`, `alipay_real_name`, `alipay_account`, `status`, `handled_at`, `note`)
VALUES
  (1, 4, 1000.00, '示例姓名A', 'demo_cherry@example.com', 'paid',     '2026-11-10 15:00:00', '演示：已打款'),
  (2, 5, 500.00,  '示例姓名B', 'demo_pomelo@example.com', 'approved', NULL,                  '演示：审核通过，待打款');

-- 流水类型: commission_in / withdraw / platform_fee / refund
INSERT IGNORE INTO `wallet_transaction`
  (`id`, `wallet_id`, `type`, `amount`, `balance_after`, `description`, `order_id`)
VALUES
  (1, 1, 'commission_in', 102.96,  1300.00, '演示：订单 4 结算佣金', '4'),
  (2, 1, 'platform_fee',  -5.15,   1294.85, '演示：平台服务费',     '4'),
  (3, 1, 'withdraw',     -1000.00, 294.85,  '演示：提现至支付宝',   NULL),
  (4, 2, 'commission_in', 129.60,  980.50,  '演示：任务 2 佣金',     '2'),
  (5, 3, 'commission_in', 60.00,   320.00,  '演示：历史订单结算',   NULL);

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================
-- 演示数据结束
-- 验证建议：
--   SELECT level, name, min_orders, max_orders, commission_bonus FROM accounts_userlevel;
--   SELECT id, nickname, level, completed_orders FROM accounts_user u
--     JOIN accounts_userprofile p ON p.user_id = u.id;
-- =============================================================
