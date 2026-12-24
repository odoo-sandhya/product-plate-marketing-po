/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onWillStart, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { debounce } from "@web/core/utils/timing";

const PAGE_SIZE = 50;

class MarketingDashboard extends Component {
    static template = "marketing.MarketingDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            activeTab: "products", // 'products' | 'history'
            loading: true,
            search: "",
            lotLength: "",
            lotWidth: "",
            lotHeight: "",
            minQty: "",
            maxQty: "",
            inStockOnly: true,
            selectedCategories: [],
            selectedProducts: [],
            selectedAttributeValues: [],
            categories: [],
            products: [],
            attributes: [],
            kpis: {
                total_lots: 0,
                in_stock_lots: 0,
                displayed_lots: 0,
                total_qty: 0,
                sent_messages: 0,
            },
            items: [],
            currentPage: 1,
            selectedLotIds: [],
            // History tab state
            historyLoading: false,
            historySearch: "",
            historyStateFilter: "all",
            historyLines: [],
        });

        this.debouncedLoadProducts = debounce(() => {
            this.state.currentPage = 1;
            this.loadDashboardData();
        }, 300);
        this.debouncedLoadHistory = debounce(() => this.loadHistoryData(), 300);

        onWillStart(async () => {
            await this.loadDashboardData();
        });
    }

    get totalPages() {
        return Math.max(1, Math.ceil(this.state.items.length / PAGE_SIZE));
    }

    get pagedItems() {
        const start = (this.state.currentPage - 1) * PAGE_SIZE;
        return this.state.items.slice(start, start + PAGE_SIZE);
    }

    get pageRangeLabel() {
        const total = this.state.items.length;
        if (!total) {
            return "0 / 0";
        }
        const start = (this.state.currentPage - 1) * PAGE_SIZE + 1;
        const end = Math.min(this.state.currentPage * PAGE_SIZE, total);
        return `${start}-${end} / ${total}`;
    }

    get historyStats() {
        const lines = this.state.historyLines || [];
        return {
            total: lines.length,
            sent: lines.filter((l) => l.state === "sent").length,
            failed: lines.filter((l) => l.state === "failed").length,
            unsaved: lines.filter((l) => l.is_unsaved).length,
        };
    }

    prevPage() {
        if (this.state.currentPage > 1) {
            this.state.currentPage -= 1;
        }
    }

    nextPage() {
        if (this.state.currentPage < this.totalPages) {
            this.state.currentPage += 1;
        }
    }

    async loadDashboardData() {
        this.state.loading = true;
        try {
            const data = await this.orm.call(
                "marketing.dashboard",
                "get_dashboard_data",
                [],
                {
                    search: this.state.search,
                    category_ids: this.state.selectedCategories,
                    product_tmpl_ids: this.state.selectedProducts,
                    attribute_value_ids: this.state.selectedAttributeValues,
                    in_stock_only: this.state.inStockOnly,
                    lot_length: this.state.lotLength !== "" ? Number(this.state.lotLength) : null,
                    lot_width: this.state.lotWidth !== "" ? Number(this.state.lotWidth) : null,
                    lot_height: this.state.lotHeight !== "" ? Number(this.state.lotHeight) : null,
                    min_qty: this.state.minQty !== "" ? Number(this.state.minQty) : null,
                    max_qty: this.state.maxQty !== "" ? Number(this.state.maxQty) : null,
                }
            );
            this.state.kpis = data.kpis || this.state.kpis;
            this.state.categories = data.categories || [];
            this.state.products = data.products || [];
            this.state.attributes = data.attributes || [];
            this.state.items = data.items || [];
            if (this.state.currentPage > this.totalPages) {
                this.state.currentPage = 1;
            }
        } catch (err) {
            this.notification.add("Failed to load marketing products.", { type: "danger" });
            console.error(err);
        } finally {
            this.state.loading = false;
        }
    }

    async loadHistoryData() {
        this.state.historyLoading = true;
        try {
            const data = await this.orm.call(
                "marketing.dashboard",
                "get_history_data",
                [],
                {
                    search: this.state.historySearch,
                    state_filter: this.state.historyStateFilter,
                }
            );
            this.state.historyLines = data.lines || [];
        } catch (err) {
            this.notification.add("Failed to load WhatsApp history.", { type: "danger" });
            console.error(err);
        } finally {
            this.state.historyLoading = false;
        }
    }

    async switchTab(tab) {
        this.state.activeTab = tab;
        if (tab === "history") {
            await this.loadHistoryData();
        } else {
            await this.loadDashboardData();
        }
    }

    onSearchInput(ev) {
        this.state.search = ev.target.value;
        this.debouncedLoadProducts();
    }

    onLotLengthInput(ev) {
        this.state.lotLength = ev.target.value;
        this.debouncedLoadProducts();
    }

    onLotWidthInput(ev) {
        this.state.lotWidth = ev.target.value;
        this.debouncedLoadProducts();
    }

    onLotHeightInput(ev) {
        this.state.lotHeight = ev.target.value;
        this.debouncedLoadProducts();
    }

    onMinQtyInput(ev) {
        this.state.minQty = ev.target.value;
        this.debouncedLoadProducts();
    }

    onMaxQtyInput(ev) {
        this.state.maxQty = ev.target.value;
        this.debouncedLoadProducts();
    }

    setInStockFilter(inStockOnly) {
        this.state.inStockOnly = inStockOnly;
        this.state.currentPage = 1;
        this.loadDashboardData();
    }

    toggleCategory(catId) {
        const idx = this.state.selectedCategories.indexOf(catId);
        if (idx >= 0) {
            this.state.selectedCategories.splice(idx, 1);
        } else {
            this.state.selectedCategories.push(catId);
        }
        this.state.currentPage = 1;
        this.loadDashboardData();
    }

    toggleProduct(prodId) {
        const idx = this.state.selectedProducts.indexOf(prodId);
        if (idx >= 0) {
            this.state.selectedProducts.splice(idx, 1);
        } else {
            this.state.selectedProducts.push(prodId);
        }
        this.state.currentPage = 1;
        this.loadDashboardData();
    }

    toggleAttributeValue(valId) {
        const idx = this.state.selectedAttributeValues.indexOf(valId);
        if (idx >= 0) {
            this.state.selectedAttributeValues.splice(idx, 1);
        } else {
            this.state.selectedAttributeValues.push(valId);
        }
        this.state.currentPage = 1;
        this.loadDashboardData();
    }

    clearAllFilters() {
        this.state.search = "";
        this.state.lotLength = "";
        this.state.lotWidth = "";
        this.state.lotHeight = "";
        this.state.minQty = "";
        this.state.maxQty = "";
        this.state.inStockOnly = true;
        this.state.selectedCategories = [];
        this.state.selectedProducts = [];
        this.state.selectedAttributeValues = [];
        this.state.currentPage = 1;
        this.loadDashboardData();
    }

    isLotSelected(lotId) {
        return this.state.selectedLotIds.includes(lotId);
    }

    toggleLotSelection(lotId) {
        const idx = this.state.selectedLotIds.indexOf(lotId);
        if (idx >= 0) {
            this.state.selectedLotIds.splice(idx, 1);
        } else {
            this.state.selectedLotIds.push(lotId);
        }
    }

    get allPagedSelected() {
        const items = this.pagedItems;
        if (!items.length) {
            return false;
        }
        return items.every((item) => this.state.selectedLotIds.includes(item.id));
    }

    toggleSelectAll() {
        const items = this.pagedItems;
        if (!items.length) {
            return;
        }
        if (this.allPagedSelected) {
            const pagedIds = new Set(items.map((i) => i.id));
            this.state.selectedLotIds = this.state.selectedLotIds.filter((id) => !pagedIds.has(id));
        } else {
            const ids = new Set(this.state.selectedLotIds);
            for (const item of items) {
                ids.add(item.id);
            }
            this.state.selectedLotIds = Array.from(ids);
        }
    }

    clearSelection() {
        this.state.selectedLotIds = [];
    }

    async sendWhatsAppForLots(lotIds) {
        if (!lotIds || !lotIds.length) {
            this.notification.add("Please select at least one product lot.", { type: "warning" });
            return;
        }
        try {
            const actionData = await this.orm.call(
                "marketing.dashboard",
                "action_open_whatsapp_wizard",
                [lotIds]
            );
            await this.action.doAction(actionData, {
                onClose: async () => {
                    await this.loadDashboardData();
                    if (this.state.activeTab === "history") {
                        await this.loadHistoryData();
                    }
                },
            });
        } catch (err) {
            this.notification.add(err.message || "Unable to open WhatsApp wizard.", { type: "danger" });
        }
    }

    async openWhatsAppSelected() {
        await this.sendWhatsAppForLots([...this.state.selectedLotIds]);
    }

    onHistorySearchInput(ev) {
        this.state.historySearch = ev.target.value;
        this.debouncedLoadHistory();
    }

    setHistoryStateFilter(stateVal) {
        this.state.historyStateFilter = stateVal;
        this.loadHistoryData();
    }

    async openHistoryRecord(historyId) {
        if (!historyId) {
            return;
        }
        await this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "marketing.history",
            res_id: historyId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("marketing_dashboard", MarketingDashboard);
