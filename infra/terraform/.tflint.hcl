plugin "terraform" {
  enabled = true
  preset  = "recommended"
}

# La version de Terraform est fixée une fois, dans versions.tf à la racine.
rule "terraform_required_version" {
  enabled = false
}
