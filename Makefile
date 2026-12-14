.PHONY: test demo serve grafico check assets

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	./bin/ara473 demo

serve:
	./bin/ara473 serve

grafico:
	./bin/ara473 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara473 grafico /tmp/ara473-grafico.svg
	diff assets/grafico.svg /tmp/ara473-grafico.svg
