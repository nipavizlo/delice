"""
RSI Mean-Reversion + Volume Confirmation — Uncle Futures community plugin (example).

Strategy idea
-------------
- Block fresh LONG entries when the market is OVERBOUGHT (high RSI) — poor R:R.
- Take high-conviction LONG bounces when OVERSOLD (low RSI) AND volume is above
  average (real participation, not a dead-market wick).
- Give a small positive lean on mild oversold while the trend isn't against us.
- Otherwise stay neutral (don't block, don't boost).

Contract
--------
Plugins are PURE: market `features` in → `PluginSignal` out. No I/O, no network,
no file/OS access — that's enforced by the sandbox's AST gate. Use
`features.get(key, default)` because not every field is guaranteed each call.
"""
from plugins.base import PluginBase, PluginSignal


class RsiVolumeReversion(PluginBase):
    name = "rsi_volume_reversion"
    version = "1.0"
    description = "Oversold-bounce LONG on low RSI + volume confirmation; blocks overbought entries."
    author = "community"
    plugin_type = "strategy"

    RSI_OVERSOLD = 32.0
    RSI_OVERBOUGHT = 70.0
    MIN_VOLUME_RATIO = 1.3

    def analyze(self, symbol, features, market_context=None):
        rsi = float(features.get("rsi_14", 50.0))
        vol_ratio = float(features.get("volume_ratio", 1.0))
        trend = float(features.get("trend_score", 0.0))

        # 1) Overbought → block new longs.
        if rsi >= self.RSI_OVERBOUGHT:
            return PluginSignal(
                allowed=False, direction="NEUTRAL", confidence=0.6,
                quality_bonus=-10,
                reason=f"Overbought (RSI {rsi:.0f}) — skip entry",
            )

        # 2) Oversold + volume confirmation → high-conviction LONG.
        if rsi <= self.RSI_OVERSOLD and vol_ratio >= self.MIN_VOLUME_RATIO:
            bonus = 20 if vol_ratio >= 2.0 else 12
            confidence = min(0.6 + (self.RSI_OVERSOLD - rsi) * 0.01, 0.9)
            return PluginSignal(
                allowed=True, direction="LONG", confidence=confidence,
                quality_bonus=bonus,
                reason=f"Oversold bounce (RSI {rsi:.0f}, vol {vol_ratio:.1f}x)",
                metadata={"rsi": rsi, "volume_ratio": vol_ratio},
            )

        # 3) Mild oversold, trend not against → small positive lean.
        if rsi < 45.0 and trend >= 0.0:
            return PluginSignal(
                allowed=True, direction="LONG", confidence=0.55,
                quality_bonus=5,
                reason=f"Mild oversold, trend ok (RSI {rsi:.0f})",
            )

        # 4) No opinion.
        return PluginSignal(
            allowed=True, direction="NEUTRAL", confidence=0.5,
            quality_bonus=0, reason=f"Neutral (RSI {rsi:.0f})",
        )
