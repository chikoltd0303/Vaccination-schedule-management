
insert into vaccine_types (code,label_en,label_ja) values
  ('tetanus','Tetanus','破傷風'),
  ('influenza','Equine Influenza','馬インフルエンザ'),
  ('ehv','Equine Herpesvirus','馬ヘルペス'),
  ('je','Japanese Encephalitis','日本脳炎')
on conflict (code) do nothing;

insert into program_templates_default (category, vaccine_code, interval_months, booster_days, notes) values
 ('racehorse','influenza',6,0,'Semiannual booster'),
 ('racehorse','tetanus',12,0,'Annual'),
 ('racehorse','ehv',6,0,'Semiannual'),
 ('broodmare','tetanus',12,0,'Annual, booster 4-6 weeks pre-foaling'),
 ('broodmare','ehv',3,0,'5,7,9 months gestation'),
 ('two_year_old','influenza',6,0,''),
 ('yearling','influenza',6,0,''),
 ('foal','tetanus',12,30,'Start 2-dose, booster ~30 days')
on conflict do nothing;
