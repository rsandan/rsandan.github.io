# Ryan's Binder

My Pokémon card collection as a digital binder: two nine-pocket pages laid out like the physical binder, a "By value" ranking, and a detail sheet for every card.

## How prices work

When the page loads, it asks the [TCGdex API](https://tcgdex.dev) for each card and shows the TCGplayer market price it returns. If a card has no live price (the Mew ex SIR and the basic energies, right now), the page uses the `price` saved in `data/collection.json`.

## Add a card

Add one object to the right page in `data/collection.json`, in pocket order (left to right, top to bottom):

```json
{"tcgdex": "30th-149", "name": "Pikachu ex", "number": "149/128", "set": "30th Celebration",
 "rarity": "Special Illustration Rare", "type": "lightning", "price": 120.00}
```

- `tcgdex`: the card's TCGdex id (`<set id>-<number>`), used for the image and live price. Use `null` for cards TCGdex has no image for; the page draws a placeholder in the card's type color.
- `type`: lightning, fire, water, psychic, darkness, metal, colorless, grass, fighting or dragon.
- `price`: fallback price in USD.

Start a new page by adding a new array to `pages`.

Card images and prices come from TCGdex. Pokémon is a trademark of Nintendo, Creatures and GAME FREAK; this is a personal fan page.
