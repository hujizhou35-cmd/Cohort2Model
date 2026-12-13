# Optional independent comparison using identical membership and standardized covariates.
suppressPackageStartupMessages(library(survival))
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1)
tab <- read.csv(args[1], stringsAsFactors = FALSE)
stopifnot(!anyDuplicated(tab$id), !anyNA(tab), all(tab$group %in% c("train","evaluate")))
dev <- subset(tab, group == "train")
val <- subset(tab, group == "evaluate")
model <- coxph(Surv(days, event) ~ age + marker, data = dev, ties = "breslow")
val$risk <- predict(model, newdata = val, type = "lp", reference = "zero")
c_stat <- concordance(Surv(days, event) ~ risk, data = val, reverse = TRUE)
cat(sprintf("%.12f %.12f %.12f %d %d\n", coef(model)[1], coef(model)[2],
            c_stat$concordance, nrow(dev), nrow(val)))
