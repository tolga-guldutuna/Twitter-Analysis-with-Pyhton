# Twitter analysis notebook instructions

- The notebook targets Tweepy 3.x and the retired Twitter v1.1 API. Do not call the live service in tests or CI.
- Read credentials only from `TWITTER_CONSUMER_KEY`, `TWITTER_CONSUMER_SECRET`, `TWITTER_ACCESS_TOKEN` and `TWITTER_ACCESS_TOKEN_SECRET`. Never commit or print their values.
- Tests run the notebook's own cells on synthetic data. Run `python -m unittest discover -s tests` after installing `requirements-test.txt`.
- Do not add tweets or profile data of real people to fixtures or outputs.
