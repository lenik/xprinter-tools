# bash completion for xprinter

_xprinter() {
    local cur prev cmds
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    cmds="status list media cutter offset feed config device print raw query version"

    case "${prev}" in
        --model|-m) COMPREPLY=( $(compgen -W "t461" -- "${cur}") ); return 0 ;;
        status) COMPREPLY=( $(compgen -W "-q --quiet" -- "${cur}") ); return 0 ;;
        list) COMPREPLY=( $(compgen -W "-j --json -l --jsonl --ndjson -0" -- "${cur}") ); return 0 ;;
        media) COMPREPLY=( $(compgen -W "info geom width height detect apply" -- "${cur}") ); return 0 ;;
        cutter) COMPREPLY=( $(compgen -W "off on tear peel none cut batch cutter_off" -- "${cur}") ); return 0 ;;
        feed) COMPREPLY=( $(compgen -W "forward back form home" -- "${cur}") ); return 0 ;;
        config) COMPREPLY=( $(compgen -W "show speed density direction reference shift codepage limitfeed" -- "${cur}") ); return 0 ;;
        device) COMPREPLY=( $(compgen -W "selftest sound beep head reprint back partial-cutter" -- "${cur}") ); return 0 ;;
        query) COMPREPLY=( $(compgen -W "allconfig cache" -- "${cur}") ); return 0 ;;
        print) COMPREPLY=( $(compgen -W "--test --preview -o --output --ruler --width --height --gap --offset --post --copies -n --landscape -l --portrait -p --dither --margin --threshold --scale --fit --fit-count --min-fill --min-font-size --font-family --font-sans --font-serif --font-mono --font-size --line-height --scale-up" -- "${cur}") ); return 0 ;;
        --fit-count) COMPREPLY=( $(compgen -W "min normal 1 2 3 4 5 6" -- "${cur}") ); return 0 ;;
    esac
    if [[ ${cur} == -* ]]; then
        COMPREPLY=( $(compgen -W "--model -m --device -d --vid --pid --json --docker --docker-auto --help --version --test --preview -o --output --ruler --width --height --gap --gap-offset --offset --post --copies -n --landscape -l --portrait -p --dither --margin --threshold --scale --fit --fit-count --min-fill --min-font-size --font-family --font-sans --font-serif --font-mono --font-size --line-height --scale-up -q --quiet -j --jsonl --ndjson -0 -v -h" -- "${cur}") )
        return 0
    fi
    COMPREPLY=( $(compgen -W "${cmds}" -- "${cur}") )
}
complete -F _xprinter xprinter
