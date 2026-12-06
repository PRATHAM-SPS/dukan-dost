/** Material Symbols icon. <Icon name="mic" fill className="text-[18px]" /> */
export default function Icon({ name, fill = false, className = '', ...rest }) {
  return <span aria-hidden="true" className={`material-symbols-outlined${fill ? ' fill' : ''} ${className}`} {...rest}>{name}</span>
}
