-- Gereçler (yağlı kağıt, çöp şiş...) eksik malzeme sayılmaz; ipucu/teknik kayıtları aday olarak işaretlenir. Idempotent.
ALTER TABLE ingredients ADD COLUMN IF NOT EXISTS is_equipment boolean NOT NULL DEFAULT false;
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS is_tip_candidate boolean NOT NULL DEFAULT false;
