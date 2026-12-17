"""D3-TP on the coins of the cubrik D3 demo agent (BNB, ADA, LINK); pre-registered in #2105 (17.12.2026)."""
import os

os.environ["COINS"] = "BNB,ADA,LINK"

import d2_staged_exit  # noqa: E402

if __name__ == "__main__":
    d2_staged_exit.main()
