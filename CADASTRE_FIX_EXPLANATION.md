# Cadastre Address Lookup Fix

## Problem

The n8n workflow was returning incorrect cadastral parcels because the **Geocode Address** node was only sending the house number to OpenStreetMap Nominatim, not the full street address.

### Root Cause

In the "Geocode Address" node, the `jsonQuery` parameter had:

```json
{
  "street": "{{ $json.house_number }}",  // ❌ WRONG - only "79"
  "city": "{{ $json.commune_name }}",
  "postalcode": "{{ $json.zip }}",
  "country": "Belgium",
  "format": "jsonv2",
  "limit": "1"
}
```

This was sending queries like:
- street: "79" (just the number!)
- city: "Saint-Gilles"
- postalcode: "1060"

OpenStreetMap Nominatim would then return **any random location** with house number "79" in that city, leading to incorrect coordinates and therefore the wrong cadastral parcel.

## Solution

Change the `street` parameter to use the full address:

```json
{
  "street": "{{ $json.raw_address }}",  // ✅ CORRECT - "79, Avenue de la Toison d'Or, Saint-Gilles, Bruxelles-Capitale, 1060, Belgique"
  "city": "{{ $json.commune_name }}",
  "postalcode": "{{ $json.zip }}",
  "country": "Belgium",
  "format": "jsonv2",
  "limit": "1"
}
```

### Why This Works

The `raw_address` field contains the full address from the webhook input:
- Example: `"79, Avenue de la Toison d'Or, Saint-Gilles, Bruxelles-Capitale, 1060, Belgique"`

This provides Nominatim with enough information to return the correct coordinates for the specific property, which then returns the correct cadastral parcel from the WFS service.

## Alternative Solutions

If you want more control over the query, you could also use:

```json
{
  "street": "{{ $json.house_number }} {{ $json.street_name_search }}",
  // ... rest of parameters
}
```

However, using `raw_address` is simpler and more reliable since it preserves the original input.

## How to Apply the Fix

1. Open your n8n workflow
2. Click on the **"Geocode Address"** node
3. In the **Query Parameters** section, find the `jsonQuery` field
4. Change line 2 from:
   ```
   "street": "{{ $json.house_number }}",
   ```
   to:
   ```
   "street": "{{ $json.raw_address }}",
   ```
5. Save and test the workflow

## Testing

After applying the fix, test with the example address:
- Input: `"79, Avenue de la Toison d'Or, Saint-Gilles, Bruxelles-Capitale, 1060, Belgique"`
- Expected: Should return the correct cadastral reference for that specific property

You can verify the fix by checking the WFS response - it should return features with the correct CaPaKey for the address you provided.
