(() => {
    const MIN_SCALE = 0.25;
    const MAX_SCALE = 3;
    const DRAG_THRESHOLD = 4;
    const WHEEL_PINCH_END_DELAY = 180;
    const SVG_BOUNDS_PADDING = 200;

    class NodiaCanvas {
        constructor(root) {
            this.root = root;
            this.world = root.querySelector("[data-canvas-world]");
            if (!this.world) {
                throw new Error("Canvas world element is required.");
            }
            this.svg = this.world.querySelector("#connections");

            this.scale = 1;
            this.translateX = 0;
            this.translateY = 0;
            this.minX = 0;
            this.minY = 0;
            this.maxX = Math.max(root.clientWidth, this.world.offsetWidth);
            this.maxY = Math.max(root.clientHeight, this.world.offsetHeight);
            this.originX = 0;
            this.originY = 0;
            this.pointers = new Map();
            this.gesture = null;
            this.wheelPinchAnchor = null;
            this.wheelPinchTimer = null;
            this.suppressNextClick = false;

            root.canvasController = this;
            this.resizeWorld();
            this.applyTransform();

            root.addEventListener("pointerdown", event => this.onPointerDown(event));
            document.addEventListener("pointermove", event => this.onPointerMove(event));
            document.addEventListener("pointerup", event => this.onPointerUp(event));
            document.addEventListener("pointercancel", event => this.onPointerCancel(event));
            root.addEventListener("lostpointercapture", event => this.onPointerCancel(event));
            window.addEventListener("blur", () => this.cancelActiveGesture());
            root.addEventListener("click", event => this.onClick(event), true);
            root.addEventListener("wheel", event => this.onWheel(event), { passive: false });
            root.addEventListener("dragstart", event => {
                if (event.target instanceof Element && event.target.closest("[data-canvas-item]")) {
                    event.preventDefault();
                }
            });
        }

        resizeWorld() {
            const previousOriginX = this.originX;
            const previousOriginY = this.originY;
            this.minX = 0;
            this.minY = 0;
            this.maxX = Math.max(this.root.clientWidth, this.world.offsetWidth);
            this.maxY = Math.max(this.root.clientHeight, this.world.offsetHeight);

            this.world.querySelectorAll("[data-canvas-item]").forEach(item => {
                if (item.offsetParent !== this.world) {
                    return;
                }
                this.minX = Math.min(this.minX, item.offsetLeft);
                this.minY = Math.min(this.minY, item.offsetTop);
                this.maxX = Math.max(this.maxX, item.offsetLeft + item.offsetWidth + SVG_BOUNDS_PADDING);
                this.maxY = Math.max(this.maxY, item.offsetTop + item.offsetHeight + SVG_BOUNDS_PADDING);
            });

            this.updateWorldOrigin(previousOriginX, previousOriginY);
            this.updateWorldGeometry();
        }

        ensureItemBounds(item) {
            if (item.offsetParent !== this.world) {
                return;
            }

            const minX = Math.min(this.minX, item.offsetLeft);
            const minY = Math.min(this.minY, item.offsetTop);
            const maxX = Math.max(this.maxX, item.offsetLeft + item.offsetWidth + SVG_BOUNDS_PADDING);
            const maxY = Math.max(this.maxY, item.offsetTop + item.offsetHeight + SVG_BOUNDS_PADDING);
            if (
                minX === this.minX &&
                minY === this.minY &&
                maxX === this.maxX &&
                maxY === this.maxY
            ) {
                return;
            }

            const previousOriginX = this.originX;
            const previousOriginY = this.originY;
            this.minX = minX;
            this.minY = minY;
            this.maxX = maxX;
            this.maxY = maxY;
            this.updateWorldOrigin(previousOriginX, previousOriginY);
            this.updateWorldGeometry();
            if (this.originX !== previousOriginX || this.originY !== previousOriginY) {
                this.applyTransform();
            }
        }

        updateWorldOrigin(previousOriginX, previousOriginY) {
            this.originX = Math.max(0, -this.minX);
            this.originY = Math.max(0, -this.minY);
            this.translateX -= (this.originX - previousOriginX) * this.scale;
            this.translateY -= (this.originY - previousOriginY) * this.scale;
        }

        updateWorldGeometry() {
            this.world.style.width = `${Math.max(this.root.clientWidth, this.maxX + this.originX)}px`;
            this.world.style.height = `${Math.max(this.root.clientHeight, this.maxY + this.originY)}px`;

            if (!this.svg) {
                return;
            }

            const left = this.minX - SVG_BOUNDS_PADDING;
            const top = this.minY - SVG_BOUNDS_PADDING;
            const width = Math.max(1, this.maxX - left + SVG_BOUNDS_PADDING);
            const height = Math.max(1, this.maxY - top + SVG_BOUNDS_PADDING);
            this.svg.style.left = `${left}px`;
            this.svg.style.top = `${top}px`;
            this.svg.style.width = `${width}px`;
            this.svg.style.height = `${height}px`;
            this.svg.style.overflow = "visible";
            this.svg.setAttribute("viewBox", `${left} ${top} ${width} ${height}`);
        }

        screenToWorld(clientX, clientY) {
            const rect = this.root.getBoundingClientRect();
            return {
                x: (clientX - rect.left - this.translateX) / this.scale - this.originX,
                y: (clientY - rect.top - this.translateY) / this.scale - this.originY,
            };
        }

        applyTransform() {
            const translateX = this.translateX + this.originX * this.scale;
            const translateY = this.translateY + this.originY * this.scale;
            this.world.style.transform =
                `translate3d(${translateX}px, ${translateY}px, 0) scale(${this.scale})`;
            this.root.style.setProperty("--canvas-scale", this.scale);
            this.root.style.setProperty("--canvas-x", `${translateX}px`);
            this.root.style.setProperty("--canvas-y", `${translateY}px`);
        }

        selectItem(item) {
            this.root.querySelectorAll("[data-canvas-item].canvas-item-selected")
                .forEach(selected => selected.classList.remove("canvas-item-selected"));
            item.classList.add("canvas-item-selected");
        }

        onPointerDown(event) {
            if (event.button !== 0 && event.button !== 1) {
                return;
            }

            const target = event.target instanceof Element ? event.target : null;
            if (!target || target.closest(
                "[data-canvas-ignore], .connection-point, .resize-handle, input, textarea, select"
            )) {
                return;
            }

            const item = target.closest("[data-canvas-item]");
            const point = { x: event.clientX, y: event.clientY };
            this.pointers.set(event.pointerId, point);

            if (this.pointers.size >= 2) {
                this.startPinch();
                event.preventDefault();
                return;
            }

            if (item && this.root.contains(item)) {
                this.selectItem(item);
                const left = Number.parseFloat(item.style.left);
                const top = Number.parseFloat(item.style.top);
                this.gesture = {
                    type: "item",
                    pointerId: event.pointerId,
                    item,
                    startX: event.clientX,
                    startY: event.clientY,
                    left: Number.isFinite(left) ? left : item.offsetLeft,
                    top: Number.isFinite(top) ? top : item.offsetTop,
                    width: item.offsetWidth,
                    height: item.offsetHeight,
                    moved: false,
                };
                return;
            }

            if (event.button === 0 || event.button === 1) {
                this.gesture = {
                    type: "pan",
                    pointerId: event.pointerId,
                    startX: event.clientX,
                    startY: event.clientY,
                    translateX: this.translateX,
                    translateY: this.translateY,
                };
                this.root.classList.add("is-panning");
                this.capturePointer(event.pointerId);
                event.preventDefault();
            }
        }

        capturePointer(pointerId) {
            if (!this.root.hasPointerCapture(pointerId)) {
                this.root.setPointerCapture(pointerId);
            }
        }

        startPinch() {
            if (this.gesture?.type === "pan") {
                this.root.classList.remove("is-panning");
            } else if (this.gesture?.type === "item") {
                this.gesture.item.classList.remove("is-dragging");
                this.finishItemGesture(this.gesture);
            }

            this.pointers.forEach((point, pointerId) => this.capturePointer(pointerId));
            const [first, second] = [...this.pointers.values()].slice(0, 2);
            const midpoint = {
                x: (first.x + second.x) / 2,
                y: (first.y + second.y) / 2,
            };
            const distance = Math.hypot(second.x - first.x, second.y - first.y);
            this.gesture = {
                type: "pinch",
                distance: Math.max(distance, 1),
                scale: this.scale,
                centerX: midpoint.x,
                centerY: midpoint.y,
                worldPoint: this.screenToWorld(midpoint.x, midpoint.y),
            };
            this.root.classList.remove("is-panning");
        }

        onPointerMove(event) {
            const pointer = this.pointers.get(event.pointerId);
            if (!pointer) {
                return;
            }
            pointer.x = event.clientX;
            pointer.y = event.clientY;

            if (this.gesture?.type === "pinch" && this.pointers.size >= 2) {
                const [first, second] = [...this.pointers.values()].slice(0, 2);
                const distance = Math.max(
                    Math.hypot(second.x - first.x, second.y - first.y),
                    1,
                );
                this.setZoom(
                    this.gesture.scale * distance / this.gesture.distance,
                    this.gesture.centerX,
                    this.gesture.centerY,
                    this.gesture.worldPoint,
                );
                event.preventDefault();
                return;
            }

            const gesture = this.gesture;
            if (!gesture || gesture.pointerId !== event.pointerId) {
                return;
            }

            if (gesture.type === "pan") {
                this.translateX = gesture.translateX + event.clientX - gesture.startX;
                this.translateY = gesture.translateY + event.clientY - gesture.startY;
                this.applyTransform();
                event.preventDefault();
                return;
            }

            const deltaX = event.clientX - gesture.startX;
            const deltaY = event.clientY - gesture.startY;
            if (!gesture.moved && Math.hypot(deltaX, deltaY) < DRAG_THRESHOLD) {
                return;
            }

            if (!gesture.moved) {
                gesture.moved = true;
                this.capturePointer(event.pointerId);
                gesture.item.classList.add("is-dragging");
                gesture.item.style.position = "absolute";
                gesture.item.style.left = `${gesture.left}px`;
                gesture.item.style.top = `${gesture.top}px`;
                gesture.item.style.width = `${gesture.width}px`;
                gesture.item.style.height = `${gesture.height}px`;
            }

            gesture.item.style.left = `${gesture.left + deltaX / this.scale}px`;
            gesture.item.style.top = `${gesture.top + deltaY / this.scale}px`;
            this.ensureItemBounds(gesture.item);
            this.root.dispatchEvent(new CustomEvent("canvas:item-moving", {
                detail: {
                    item: gesture.item,
                    x: Number.parseFloat(gesture.item.style.left),
                    y: Number.parseFloat(gesture.item.style.top),
                },
            }));
            event.preventDefault();
        }

        onPointerUp(event) {
            this.finishPointer(event);
        }

        onPointerCancel(event) {
            this.finishPointer(event, true);
        }

        finishPointer(event, cancelled = false) {
            this.pointers.delete(event.pointerId);
            if (this.gesture?.type === "pinch") {
                if (cancelled || this.pointers.size < 2) {
                    this.gesture = null;
                }
                this.releasePointerCapture(event.pointerId);
                return;
            }

            const gesture = this.gesture;
            if (!gesture || gesture.pointerId !== event.pointerId) {
                this.releasePointerCapture(event.pointerId);
                return;
            }

            if (gesture.type === "pan") {
                this.root.classList.remove("is-panning");
            } else {
                gesture.item.classList.remove("is-dragging");
                this.finishItemGesture(gesture);
            }

            this.gesture = null;
            this.releasePointerCapture(event.pointerId);
        }

        finishItemGesture(gesture) {
            if (gesture.moved) {
                this.suppressNextClick = true;
                setTimeout(() => {
                    this.suppressNextClick = false;
                }, 0);
                const position = {
                    item: gesture.item,
                    x: Number.parseFloat(gesture.item.style.left),
                    y: Number.parseFloat(gesture.item.style.top),
                };
                this.root.dispatchEvent(new CustomEvent("canvas:item-move", {
                    detail: position,
                }));
            }
        }

        releasePointerCapture(pointerId) {
            if (this.root.hasPointerCapture(pointerId)) {
                this.root.releasePointerCapture(pointerId);
            }
        }

        cancelActiveGesture() {
            const gesture = this.gesture;
            const pointerIds = [...this.pointers.keys()];
            this.pointers.clear();
            this.gesture = null;
            this.root.classList.remove("is-panning");
            if (gesture?.type === "item") {
                gesture.item.classList.remove("is-dragging");
                this.finishItemGesture(gesture);
            }
            pointerIds.forEach(pointerId => this.releasePointerCapture(pointerId));
        }

        onClick(event) {
            if (this.suppressNextClick) {
                event.preventDefault();
                event.stopImmediatePropagation();
                this.suppressNextClick = false;
                return;
            }

            const target = event.target instanceof Element ? event.target : null;
            const item = target?.closest("[data-canvas-item]");
            if (item && this.root.contains(item)) {
                this.selectItem(item);
            }
        }

        onWheel(event) {
            const target = event.target instanceof Element ? event.target : null;
            if (target?.closest("[data-canvas-ignore]")) {
                return;
            }

            if (this.gesture?.type === "pinch" && this.pointers.size >= 2) {
                event.preventDefault();
                return;
            }

            const isTrackpadPinch = event.ctrlKey;
            const delta = isTrackpadPinch
                ? event.deltaY
                : event.deltaY || event.deltaX;
            if (!delta) {
                return;
            }
            const deltaUnit = event.deltaMode === WheelEvent.DOM_DELTA_LINE
                ? 16
                : event.deltaMode === WheelEvent.DOM_DELTA_PAGE
                    ? (event.deltaY ? this.root.clientHeight : this.root.clientWidth)
                    : 1;
            const zoomFactor = Math.exp(-delta * deltaUnit * 0.001);
            let clientX = event.clientX;
            let clientY = event.clientY;

            if (isTrackpadPinch) {
                if (!this.wheelPinchAnchor) {
                    this.wheelPinchAnchor = { x: clientX, y: clientY };
                }
                clearTimeout(this.wheelPinchTimer);
                this.wheelPinchTimer = setTimeout(() => {
                    this.wheelPinchAnchor = null;
                    this.wheelPinchTimer = null;
                }, WHEEL_PINCH_END_DELAY);
                clientX = this.wheelPinchAnchor.x;
                clientY = this.wheelPinchAnchor.y;
            } else {
                clearTimeout(this.wheelPinchTimer);
                this.wheelPinchAnchor = null;
                this.wheelPinchTimer = null;
            }

            this.zoomAt(this.scale * zoomFactor, clientX, clientY);
            event.preventDefault();
        }

        zoomAt(requestedScale, clientX, clientY, worldPoint = null) {
            const rect = this.root.getBoundingClientRect();
            const anchorX = clientX - rect.left;
            const anchorY = clientY - rect.top;
            const point = worldPoint || this.screenToWorld(clientX, clientY);
            this.setZoom(requestedScale, anchorX + rect.left, anchorY + rect.top, point);
        }

        setZoom(requestedScale, clientX, clientY, worldPoint) {
            const rect = this.root.getBoundingClientRect();
            this.scale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, requestedScale));
            this.translateX = clientX - rect.left - (worldPoint.x + this.originX) * this.scale;
            this.translateY = clientY - rect.top - (worldPoint.y + this.originY) * this.scale;
            this.applyTransform();
        }
    }

    document.querySelectorAll("[data-canvas]").forEach(root => new NodiaCanvas(root));
})();
