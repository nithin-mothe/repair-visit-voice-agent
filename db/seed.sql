-- Mock data only. The phone numbers are not real.
INSERT INTO technicians (name) VALUES ('Ravi'), ('Salma'), ('Joseph');

INSERT INTO customers (name, phone, language) VALUES
    ('Anita Rao',      '+91 00000 00001', 'en'),
    ('Vikram Singh',   '+91 00000 00002', 'hi'),
    ('Fatima Khan',    '+91 00000 00003', 'en'),
    ('Suresh Kumar',   '+91 00000 00004', 'en'),
    ('Priya Nair',     '+91 00000 00005', 'en'),
    ('Imran Sheikh',   '+91 00000 00006', 'en'),
    ('Kavita Joshi',   '+91 00000 00007', 'en'),
    ('Arjun Reddy',    '+91 00000 00008', 'en'),
    ('Sunita Devi',    '+91 00000 00009', 'hi'),
    ('Thomas George',  '+91 00000 00010', 'en'),
    -- waiting list
    ('Meena Pillai',   '+91 00000 00011', 'en'),
    ('Rahul Verma',    '+91 00000 00012', 'hi'),
    ('Geeta Kulkarni', '+91 00000 00013', 'en'),
    ('Yusuf Ali',      '+91 00000 00014', 'en');

INSERT INTO visits (customer_id, visit_date, appliance)
SELECT id, CURRENT_DATE + 1, appliance
FROM (VALUES (1, 'washing machine'), (2, 'AC'), (3, 'fridge'), (4, 'microwave'),
             (5, 'AC'), (6, 'geyser'), (7, 'fridge'), (8, 'washing machine'),
             (9, 'fridge'), (10, 'TV')) AS v(id, appliance);

-- 3 technicians x 4 slots = 12 places. 10 are taken, so only 16-18 has room (2 places).
INSERT INTO schedule (technician_id, visit_date, slot, visit_id, reason)
SELECT technician_id, CURRENT_DATE + 1, slot, visit_id, 'Original booking'
FROM (VALUES (1, '09-11', 1), (2, '09-11', 2), (3, '09-11', 3),
             (1, '11-13', 4), (2, '11-13', 5), (3, '11-13', 6),
             (1, '14-16', 7), (2, '14-16', 8), (3, '14-16', 9),
             (1, '16-18', 10)) AS s(technician_id, slot, visit_id);

-- They wait because the slot they want is full.
INSERT INTO waiting_list (customer_id, appliance, wanted_slot) VALUES
    (11, 'fridge', '09-11'), (12, 'AC', '14-16'), (13, 'geyser', '09-11'), (14, 'TV', '11-13');
