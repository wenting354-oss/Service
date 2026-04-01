INSERT INTO documents(content, embedding, metadata)
VALUES
('TrashCerebra supports a fast cerebellum loop and a slow brain loop.', '[0.1,0.2,0.3,0.4]'::vector, '{}'::jsonb)
ON CONFLICT DO NOTHING;
