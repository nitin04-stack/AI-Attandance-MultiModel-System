import {
    Children,
    Fragment,
    isValidElement,
    useEffect,
    useId,
    useRef,
    useState
} from "react";

import { ChevronDown, Check, X } from "lucide-react";

import "./ResponsiveSelect.css";


function extractOptions(children, groupDisabled = false) {

    const options = [];

    Children.forEach(children, child => {

        if (!isValidElement(child)) return;

        if (
            child.type === Fragment ||
            child.type === "optgroup"
        ) {

            options.push(
                ...extractOptions(
                    child.props.children,
                    groupDisabled ||
                    Boolean(child.props.disabled)
                )
            );

            return;
        }

        if (child.type !== "option") return;

        options.push({

            value: String(
                child.props.value ??
                child.props.children ??
                ""
            ),

            label: child.props.children,

            disabled:
                groupDisabled ||
                Boolean(child.props.disabled)
        });
    });

    return options;
}


export default function ResponsiveSelect({

    children,

    value,

    defaultValue,

    onChange,

    disabled = false,

    required = false,

    className = "",

    id,

    name,

    multiple = false,

    size,

    style,

    ...props

}) {

    const generatedId = useId();

    const selectId = id || generatedId;

    const dialogRef = useRef(null);

    const selectRef = useRef(null);

    const triggerRef = useRef(null);

    const options = extractOptions(children);

    const [internalValue, setInternalValue] = useState(
        String(
            defaultValue ??
            options[0]?.value ??
            ""
        )
    );

    const selectedValue = String(
        value ?? internalValue
    );

    const selected = options.find(
        option => option.value === selectedValue
    );

    const [open, setOpen] = useState(false);

    const [search, setSearch] = useState("");

    const [error, setError] = useState(false);


    function labelText(node) {

        if (
            typeof node === "string" ||
            typeof node === "number"
        ) {

            return String(node);
        }

        if (Array.isArray(node)) {

            return node.map(labelText).join("");
        }

        if (isValidElement(node)) {

            return labelText(
                node.props.children
            );
        }

        return "";
    }


    const filteredOptions = options.filter(

        option => labelText(option.label)
            .toLowerCase()
            .includes(search.toLowerCase())
    );


    function closeMenu() {

        const dialog = dialogRef.current;

        if (dialog?.open) {

            dialog.close();
        }

        setOpen(false);

        setSearch("");
    }


    function openMenu() {

        if (disabled) return;

        const dialog = dialogRef.current;

        if (dialog && !dialog.open) {

            dialog.showModal();

            setOpen(true);
        }
    }


    function chooseOption(option) {

        if (disabled || option.disabled) return;

        const nativeSelect = selectRef.current;

        if (!nativeSelect) return;

        const nextValue = option.value;

        if (nextValue !== selectedValue) {

            // Dispatch a real native change event,
            // preserving existing React handlers.

            const setter =
                Object.getOwnPropertyDescriptor(
                    HTMLSelectElement.prototype,
                    "value"
                )?.set;

            if (setter) {

                setter.call(
                    nativeSelect,
                    nextValue
                );

            } else {

                nativeSelect.value = nextValue;
            }

            nativeSelect.dispatchEvent(

                new Event("change", {
                    bubbles: true
                })
            );
        }

        setError(false);

        closeMenu();

        triggerRef.current?.focus();
    }


    useEffect(() => {

        if (disabled && dialogRef.current?.open) {

            dialogRef.current.close();
        }

    }, [disabled]);


    useEffect(() => {

        if (selectedValue !== "") {

            setError(false);
        }

    }, [selectedValue]);


    // Preserve native behavior for multi-select
    // and explicit listbox controls.

    if (multiple || Number(size) > 1) {

        return (

            <select

                {...props}

                id={id}

                name={name}

                value={value}

                defaultValue={defaultValue}

                multiple={multiple}

                size={size}

                disabled={disabled}

                required={required}

                className={className}

                style={style}

                onChange={onChange}

            >

                {children}

            </select>
        );
    }


    return (

        <div className="rs-container">

            {/* Real select preserves form validation,
                form data and React change handlers. */}

            <select

                {...props}

                ref={selectRef}

                id={selectId}

                name={name}

                value={selectedValue}

                required={required}

                disabled={disabled}

                tabIndex={-1}

                aria-hidden="true"

                className="rs-native"

                onInvalid={event => {

                    event.preventDefault();

                    setError(true);

                    triggerRef.current?.focus();
                }}

                onChange={event => {

                    if (value === undefined) {

                        setInternalValue(
                            event.target.value
                        );
                    }

                    onChange?.(event);
                }}

            >

                {children}

            </select>


            <button

                ref={triggerRef}

                type="button"

                className={
                    `rs-trigger ${className}`
                }

                style={style}

                disabled={disabled}

                aria-haspopup="dialog"

                aria-expanded={open}

                aria-invalid={error}

                aria-label={
                    props["aria-label"] ||
                    labelText(selected?.label) ||
                    "Select an option"
                }

                onClick={openMenu}

            >

                <span className="rs-selected">

                    {
                        selected?.label ??
                        "Select an option"
                    }

                </span>

                <ChevronDown

                    size={19}

                    className="rs-chevron"

                />

            </button>


            {error && (

                <span

                    className="rs-error"

                    role="alert"

                >

                    Please select an option.

                </span>
            )}


            <dialog

                ref={dialogRef}

                className="rs-dialog"

                aria-labelledby={`${selectId}-title`}

                onClick={event => {

                    if (
                        event.target ===
                        dialogRef.current
                    ) {

                        closeMenu();
                    }
                }}

                onClose={() => {

                    setOpen(false);

                    setSearch("");
                }}

            >

                <div className="rs-sheet">

                    <div className="rs-header">

                        <h3 id={`${selectId}-title`}>

                            Select an option

                        </h3>

                        <button

                            type="button"

                            className="rs-close"

                            aria-label="Close options"

                            onClick={closeMenu}

                        >

                            <X size={22} />

                        </button>

                    </div>


                    {options.length > 8 && (

                        <input

                            type="search"

                            className="rs-search"

                            placeholder="Search options..."

                            aria-label="Search options"

                            value={search}

                            onChange={event =>

                                setSearch(
                                    event.target.value
                                )
                            }

                        />
                    )}


                    <div className="rs-options">

                        {filteredOptions.map(

                            (option, index) => (

                                <button

                                    type="button"

                                    key={
                                        `${option.value}-${index}`
                                    }

                                    disabled={
                                        disabled ||
                                        option.disabled
                                    }

                                    aria-pressed={
                                        option.value ===
                                        selectedValue
                                    }

                                    className={

                                        "rs-option" +

                                        (
                                            option.value ===
                                            selectedValue

                                            ? " rs-active"

                                            : ""
                                        )
                                    }

                                    onClick={() =>

                                        chooseOption(option)
                                    }

                                >

                                    <span>

                                        {option.label}

                                    </span>

                                    {
                                        option.value ===
                                        selectedValue && (

                                            <Check size={18} />

                                        )
                                    }

                                </button>
                            )
                        )}


                        {filteredOptions.length === 0 && (

                            <p className="rs-empty">

                                No options available

                            </p>
                        )}

                    </div>

                </div>

            </dialog>

        </div>
    );
}
