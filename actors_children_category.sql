WITH ranked_actors AS (
    SELECT 
        ai.first_name,
        ai.last_name,
        DENSE_RANK() OVER (
            ORDER BY COALESCE(JSONB_ARRAY_LENGTH(ai.film_info -> 'Children'), 0) DESC
        ) AS rnk
    FROM 
        public.actor_info ai
)
SELECT 
    first_name,
    last_name
FROM 
    ranked_actors
WHERE 
    rnk = 1;
