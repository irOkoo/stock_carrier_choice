def fake_fixed_send_shipping(self, pickings):
    """Stand-in for a carrier API call: returns one tracking number per transfer."""
    return [{"exact_price": 0.0, "tracking_number": f"TRK-{p.id}"} for p in pickings]
