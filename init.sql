-- ============================================================
-- 词汇数据管理平台 - 数据库初始化脚本
-- MySQL 8.0  |  Character set: utf8mb4
-- ============================================================

DROP TABLE IF EXISTS vocabulary;

CREATE TABLE vocabulary (
    id          BIGINT          NOT NULL COMMENT 'ID格式: YY(2位)+领域代码(2位)+序号(6位)',
    domain      VARCHAR(20)     NOT NULL COMMENT '领域名称: 医疗/制造业/能源 等',
    domain_code CHAR(2)         NOT NULL COMMENT '领域代码: 01-11',
    en          TEXT            COMMENT 'English term',
    ar          TEXT            COMMENT 'Arabic term',
    es          TEXT            COMMENT 'Spanish term',
    ja          TEXT            COMMENT 'Japanese term',
    zh          TEXT            COMMENT 'Chinese term',
    date        DATE            NOT NULL DEFAULT (CURDATE()),
    created_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_domain_code  (domain_code),
    INDEX idx_date         (date),
    INDEX idx_en           (en(100)),
    INDEX idx_zh           (zh(100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 示例数据：医疗(01) x4 | 金融(07) x3 | 科技(08) x3
-- ID格式示例：2601000001 = 2026年 + 医疗(01) + 第1条
-- ============================================================

INSERT INTO vocabulary (id, domain, domain_code, en, ar, es, ja, zh, date) VALUES

-- 医疗 (domain_code=01)
(2601000001, '医疗', '01',
 'hypertension',
 'ارتفاع ضغط الدم',
 'hipertensión',
 '高血圧',
 '高血压',
 '2026-01-15'),

(2601000002, '医疗', '01',
 'diabetes mellitus',
 'داء السكري',
 'diabetes mellitus',
 '糖尿病',
 '糖尿病',
 '2026-01-20'),

(2601000003, '医疗', '01',
 'myocardial infarction',
 'احتشاء عضلة القلب',
 'infarto de miocardio',
 '心筋梗塞',
 '心肌梗死',
 '2026-02-03'),

(2601000004, '医疗', '01',
 'electrocardiogram',
 'تخطيط القلب',
 'electrocardiograma',
 '心電図',
 '心电图',
 '2026-02-10'),

-- 金融 (domain_code=07)
(2607000001, '金融', '07',
 'quantitative easing',
 'التيسير الكمي',
 'flexibilización cuantitativa',
 '量的緩和',
 '量化宽松',
 '2026-01-08'),

(2607000002, '金融', '07',
 'derivatives market',
 'سوق المشتقات',
 'mercado de derivados',
 'デリバティブ市場',
 '衍生品市场',
 '2026-01-22'),

(2607000003, '金融', '07',
 'credit default swap',
 'مقايضة التخلف عن السداد',
 'permuta de incumplimiento crediticio',
 'クレジット・デフォルト・スワップ',
 '信用违约互换',
 '2026-03-01'),

-- 科技 (domain_code=08)
(2608000001, '科技', '08',
 'large language model',
 'نموذج لغوي كبير',
 'modelo de lenguaje grande',
 '大規模言語モデル',
 '大语言模型',
 '2026-02-14'),

(2608000002, '科技', '08',
 'quantum computing',
 'الحوسبة الكمية',
 'computación cuántica',
 '量子コンピューティング',
 '量子计算',
 '2026-02-28'),

(2608000003, '科技', '08',
 'edge computing',
 'الحوسبة الطرفية',
 'computación en el borde',
 'エッジコンピューティング',
 '边缘计算',
 '2026-03-10');
