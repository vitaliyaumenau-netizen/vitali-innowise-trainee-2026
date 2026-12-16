WITH ranked_categories AS (
    SELECT 
        c3.city,
        c.name,
        DENSE_RANK() OVER (
            PARTITION BY c3.city_id 
            ORDER BY SUM(r.return_date - r.rental_date) DESC NULLS LAST
        ) AS rnk
    FROM 
        public.category c
    INNER JOIN public.film_category fc 
        ON c.category_id = fc.category_id
    INNER JOIN public.inventory i 
        ON fc.film_id = i.film_id
    INNER JOIN public.rental r 
        ON r.inventory_id = i.inventory_id
    INNER JOIN public.customer c2 
        ON c2.customer_id = r.customer_id 
    INNER JOIN public.address a
        ON c2.address_id = a.address_id
    INNER JOIN public.city c3 
        ON a.city_id = c3.city_id
    WHERE 
        c3.city ILIKE 'a%'
        OR c3.city LIKE '%-%'
    GROUP BY 
        c3.city_id,
        c3.city,
        c.name
)
SELECT 
    city,
    name
FROM 
    ranked_categories
WHERE 
    city ILIKE 'a%'
    AND rnk = 1

UNION ALL

SELECT 
    city,
    name
FROM 
    ranked_categories
WHERE 
    city LIKE '%-%'
    AND rnk = 1;

