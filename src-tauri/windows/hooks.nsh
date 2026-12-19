!macro NSIS_HOOK_POSTUNINSTALL
  IfSilent novacode_feedback_done
  MessageBox MB_YESNO|MB_ICONINFORMATION "Lo sentimos mucho que borres la app, en el repositorio de GitHub haz un Issue si algo paso.$\r$\n$\r$\n¿Quieres abrir GitHub Issues?" IDNO novacode_feedback_done
  ExecShell "open" "https://github.com/PowerSyntax/NovaCode/issues"
  novacode_feedback_done:
!macroend
