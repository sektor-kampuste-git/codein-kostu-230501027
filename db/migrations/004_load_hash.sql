-- load_hash: ayrıştırılmış kaydın tamamının özeti. content_hash yalnızca ham içeriği kapsadığından
-- ayrıştırıcı düzeltmeleri yeniden yüklemeyi tetiklemiyordu. Idempotent.
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS load_hash text;
