# Shopping Search Ranking Requirements

## Request and response

- Receive a search query and up to 200 product candidates from an existing
  upstream retrieval service.
- Each candidate includes a product ID and retrieval score.
- Return the top 20 products ranked for relevance to the query, potentially
  using user context.

## Available dependencies and data

- An online feature service can provide recent purchase history and broad
  preferences for signed-in users.
- Anonymous or new users may not have user features.
- The upstream retrieval service discovers candidates, maintains index
  freshness (including new products), and enforces product permissions.
- Check product availability before returning products.

## Performance and scale

- Complete from candidate receipt through ranked response, including feature
  fetching, within 100 ms at p99.
- Average traffic is 1,000 requests per second and can burst to 5,000 requests
  per second.

## Required edge cases

- Account for missing or stale product-availability data.
- Account for missing user features.
