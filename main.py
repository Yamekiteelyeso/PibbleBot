import logging
from config import load_settings
from core.bot import PibbleBot
def main():
    s=load_settings()
    logging.basicConfig(level=getattr(logging,s.log_level.upper(),logging.INFO),format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    PibbleBot(s).run(s.token,log_handler=None)
if __name__=="__main__": main()
