BASISDATA_ROOT_URL := https://basisdata.nl/hwh-portal/20230609_tmp/links/nationaal/Nederland
RUN_PY_SCRIPT := uv run --script
GENERATE_STAC_GEOPARQUET := $(RUN_PY_SCRIPT) scripts/generate-stac-geoparquet.py

data/collections.json: \
	data/AHN2.parquet \
	data/AHN3.parquet \
	data/AHN4.parquet \
	data/AHN5.parquet \
	data/AHN6.parquet \
	data/BM2021.parquet \
	data/BM2022.parquet \
	data/BM2023.parquet \
	data/BM2024.parquet \
	data/BM2025.parquet \
	data/BM2026.parquet
	$(RUN_PY_SCRIPT) scripts/extract-collections.py $^ -o $@

data/AHN%.parquet: resources/AHN%_KM_DSM05.json resources/AHN%_KM_DSM5.json resources/AHN%_KM_DTM05.json resources/AHN%_KM_DTM5.json resources/AHN%_KM_PC.json
	@mkdir -p data/
	$(GENERATE_STAC_GEOPARQUET) ahn \
		--id $* \
		--DSM05 resources/AHN$*_KM_DSM05.json \
		--DSM5 resources/AHN$*_KM_DSM5.json \
		--DTM05 resources/AHN$*_KM_DTM05.json \
		--DTM5 resources/AHN$*_KM_DTM5.json \
		--PC resources/AHN$*_KM_PC.json \
		$@

data/AHN6.parquet: resources/AHN6_KM_DSM05.json resources/AHN6_KM_DSM5.json resources/AHN6_KM_DTM05.json resources/AHN6_KM_DTM5.json resources/AHN6_KM_PC_COPC.json
	@mkdir -p data/
	$(GENERATE_STAC_GEOPARQUET) ahn \
		--id 6 \
		--DSM05 resources/AHN6_KM_DSM05.json \
		--DSM5 resources/AHN6_KM_DSM5.json \
		--DTM05 resources/AHN6_KM_DTM05.json \
		--DTM5 resources/AHN6_KM_DTM5.json \
		--PC resources/AHN6_KM_PC_COPC.json \
		$@

data/BM%.parquet: resources/BM_HRL%O_TIF.json
	@mkdir -p data/
	$(GENERATE_STAC_GEOPARQUET) bm \
		--id $* \
		--RGB resources/BM_HRL$*O_TIF.json \
		$@

data/BM2025.parquet data/BM2026.parquet: data/BM%.parquet: resources/BM_HRL%O_RGB_TIF.json resources/BM_HRL%O_CIR_TIF.json
	@mkdir -p data/
	$(GENERATE_STAC_GEOPARQUET) bm \
		--id $* \
		--RGB resources/BM_HRL$*O_RGB_TIF.json \
		--CIR resources/BM_HRL$*O_CIR_TIF.json \
		$@

# download files only if remote files have been updated
resources/%.json: force
	@mkdir -p resources/
	curl -fsSLR -z $@ -o $@ $(BASISDATA_ROOT_URL)/$*.json

force:

.PRECIOUS: resources/%.json
.PHONY: force
