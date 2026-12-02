# Best price unloading (PRICE)
The vehicle setting "Best price unloading" (off, one stop, each product) picks the selling point of the unload
target's folder that pays the most for what is on board, for pickup and deliver and for unload. Code:
`scripts/Manager/BestPrice.lua`, called from `PickupAndDeliverMode`, `UnloadAtMode` and the trailer module.

## The load
- **PRICE-001** The load is what the vehicle's units carry per fill type; the vehicle's own tanks (diesel, DEF, air,
  electric charge, methane) are never counted as load.
- **PRICE-002** Pallets on Universal Autoload trailers and strapped pallets and bales count as load (see UNL-031,
  LOAD-020).

## Choosing the target
- **PRICE-010** One stop: the target of the folder where everything on board together brings the most; the vehicle's
  unload target is switched to it and the message says `Driver of <name> sells at the best price at <target>
  (<selling point>)`.
- **PRICE-011** Each product: the product worth the most goes first, to the target that pays the most for it; that
  stop only unloads the products that get their best price there, and the message lists them
  (`B (Port): Canola, Wheat`).
- **PRICE-012** A selling point counts for the target nearest to it within 60 m (`MAX_DISTANCE`) only; of several
  selling points near one target the nearest counts, and one further away counts nowhere. When the nearest target
  does not take the product (its unload list), the price goes to the next nearest.
- **PRICE-013** Best price does nothing when it is off, when "use folders" is off, or when the unload target is in
  "All" (not in a folder); in unload mode (the first target) there is only one stop. In pickup and deliver it is only
  used while target rotation for unloading is off.
- **PRICE-014** An old savegame's "yes" counts as one stop.
- **PRICE-015** Best price plans only with the products the vehicle unloads (its unload list) and only at targets
  that take them; when nothing it unloads is taken anywhere, it does not plan.

## Several stops
- **PRICE-020** In pickup and deliver with each product, after a stop that sold something and with something sellable
  left, the vehicle drives on to the next target for what is left (at most 5 stops per load, `MAX_STOPS`); the next
  load counts from zero again.
- **PRICE-021** A product nobody in the folder buys, or a stop that sold nothing, ends the chain: no endless waiting.
- **PRICE-022** At each stop a trailer (or a compartment that tips on its own) tips only if its product is one of the
  stop's products; with one stop or best price off nothing is held back.
- **PRICE-023** With best price active, a stop is done when the selling point takes nothing more (also with
  something left on board); with best price off it is not.
- **PRICE-024** When AutoDrive stops, the best price state of the run is cleared, and the product list of a stop only
  holds trailers back in pickup and deliver and in deliver to, never in another mode.
