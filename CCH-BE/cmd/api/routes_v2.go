package main

import (
	"context"
	"database/sql"
	"log"
	"time"

	"github.com/gofiber/fiber/v3"

	"cch.local/backend/internal/modules/auth"
	"cch.local/backend/internal/modules/content"
	contentcontroller "cch.local/backend/internal/modules/content/controller"
	contentrepository "cch.local/backend/internal/modules/content/repository"
	"cch.local/backend/internal/modules/core"
	corecontroller "cch.local/backend/internal/modules/core/controller"
	"cch.local/backend/internal/modules/stats"
	statscontroller "cch.local/backend/internal/modules/stats/controller"
	statsrepository "cch.local/backend/internal/modules/stats/repository"
	"cch.local/backend/internal/platform/config"
	"cch.local/backend/internal/platform/httpapi"
)

// registerAPIV2Routes mounts the PostgreSQL-backed Dual-Engine `/api/v2` route
// group side-by-side with `/api/v1` (MariaDB) using the exact same Controllers
// and Services via the `cch-pgx` SQL dialect compatibility driver.
func registerAPIV2Routes(app fiber.Router, settings config.Settings, pgDB *sql.DB) {
	apiV2 := app.Group("/api/v2")

	apiV2.Get("/", func(ctx fiber.Ctx) error {
		return ctx.JSON(fiber.Map{
			"name":     "cch-be",
			"version":  "v2",
			"engine":   "postgresql",
			"database": settings.Postgres.Database,
			"enabled":  pgDB != nil,
		})
	})

	apiV2.Get("/healthz", func(ctx fiber.Ctx) error {
		if pgDB == nil {
			return ctx.Status(fiber.StatusServiceUnavailable).JSON(fiber.Map{
				"service":  "cch-be",
				"version":  "v2",
				"engine":   "postgresql",
				"database": settings.Postgres.Database,
				"status":   "disabled",
				"message":  "PostgreSQL API v2 is not enabled or unreachable (set CCH_PG_ENABLED=true)",
			})
		}

		pingCtx, cancel := context.WithTimeout(ctx.Context(), 3*time.Second)
		defer cancel()
		if err := pgDB.PingContext(pingCtx); err != nil {
			return ctx.Status(fiber.StatusServiceUnavailable).JSON(fiber.Map{
				"service":  "cch-be",
				"version":  "v2",
				"engine":   "postgresql",
				"database": settings.Postgres.Database,
				"status":   "degraded",
				"error":    err.Error(),
			})
		}

		var pgVersion string
		_ = pgDB.QueryRowContext(pingCtx, "SHOW server_version").Scan(&pgVersion)

		counts := fiber.Map{}
		for _, item := range []struct {
			key   string
			query string
		}{
			{"cchentri", "SELECT COUNT(*) FROM cchentri"},
			{"cchfust", "SELECT COUNT(*) FROM cchfust"},
			{"cch_kantor", "SELECT COUNT(*) FROM cch_kantor"},
			{"cch_users", "SELECT COUNT(*) FROM cch_users"},
		} {
			var n int64
			if err := pgDB.QueryRowContext(pingCtx, item.query).Scan(&n); err == nil {
				counts[item.key] = n
			}
		}

		return ctx.JSON(fiber.Map{
			"service":        "cch-be",
			"version":        "v2",
			"engine":         "postgresql",
			"server_version": pgVersion,
			"database":       settings.Postgres.Database,
			"status":         "ok",
			"tables_sample":  counts,
		})
	})

	apiV2.Get("/readyz", func(ctx fiber.Ctx) error {
		if pgDB == nil {
			return ctx.Status(fiber.StatusServiceUnavailable).JSON(fiber.Map{
				"service": "cch-be",
				"version": "v2",
				"engine":  "postgresql",
				"status":  "not_ready",
			})
		}
		pingCtx, cancel := context.WithTimeout(ctx.Context(), 2*time.Second)
		defer cancel()
		if err := pgDB.PingContext(pingCtx); err != nil {
			return ctx.Status(fiber.StatusServiceUnavailable).JSON(fiber.Map{
				"service": "cch-be",
				"version": "v2",
				"engine":  "postgresql",
				"status":  "not_ready",
				"error":   err.Error(),
			})
		}
		return ctx.JSON(fiber.Map{
			"service":  "cch-be",
			"version":  "v2",
			"engine":   "postgresql",
			"database": settings.Postgres.Database,
			"status":   "ready",
		})
	})

	if pgDB == nil {
		return
	}

	// Core endpoints under /api/v2/core/* & /api/v2/public/*
	coreSvc := core.NewService(pgDB)
	coreCtrl := corecontroller.New(coreSvc)
	coreCtrl.Register(apiV2)
	apiV2.Get("/public/track", coreCtrl.TrackPublic)
	apiV2.Get("/public/stats", coreCtrl.GetPublicStats)

	// Public visitor hit beacon under /api/v2/stats/hit (no JWT required)
	if settings.StatsAPIEnabled {
		statsRepo := statsrepository.NewMySQLRepository(pgDB)
		statsSvc := stats.NewService(nil, statsRepo)
		statsPublicCtrl := statscontroller.New(statsSvc)
		apiV2.Post("/stats/hit", statsPublicCtrl.RecordHit)
	}

	// Content & contextual help endpoints under /api/v2/content/* (no JWT required)
	if settings.ContentAPIEnabled {
		contentRepo := contentrepository.NewMySQLRepository(pgDB)
		contentSvc := content.NewService(contentRepo)
		contentCtrl := contentcontroller.New(contentSvc)
		contentCtrl.RegisterApi(apiV2)
	}

	// Authentication & staff self-registration under /api/v2/auth/* (no JWT required)
	if settings.JWT.Configured() {
		authHandler := auth.NewHandler(pgDB, &settings)
		authV2 := apiV2.Group("/auth")
		authV2.Post("/login", authHandler.Login)
		authV2.Post("/register", authHandler.Register)
		authV2.Get("/register/options", authHandler.GetRegisterOptions)
	}

	// Guest intake public routes under /api/v2
	if r, err := guestIntakeSessionRoutes(settings.GuestIntakeSession, settings.JWT, pgDB); err == nil && r != nil {
		r(apiV2)
	}
	if r, err := guestIntakeSubmissionRoutes(settings.GuestIntakeSubmission, settings.GuestIntakeSession, settings.JWT, pgDB); err == nil && r != nil {
		r(apiV2)
	}

	// Reuse ALL existing versioned module registrars with the PostgreSQL *sql.DB
	v2Registrars := make([]httpapi.VersionedRouteRegistrar, 0, 40)
	addErr := func(name string, reg httpapi.VersionedRouteRegistrar, err error) {
		if err != nil {
			log.Printf("[API v2 PG] skip %s: %v", name, err)
			return
		}
		if reg != nil {
			v2Registrars = append(v2Registrars, reg)
		}
	}

	reg, err := callCenterComplaintRoutes(settings, pgDB)
	addErr("complaints.read", reg, err)
	reg, err = callCenterComplaintCreateRoutes(settings, pgDB)
	addErr("complaints.create", reg, err)
	reg, err = callCenterComplaintUpdateRoutes(settings, pgDB)
	addErr("complaints.update", reg, err)
	reg, err = callCenterStatusWriteRoutes(settings, pgDB)
	addErr("complaints.status", reg, err)
	reg, err = callCenterFollowUpPlanRoutes(settings, pgDB)
	addErr("followups.plan", reg, err)
	reg, err = callCenterFollowUpRealizationRoutes(settings, pgDB)
	addErr("followups.realize", reg, err)
	reg, err = callCenterFollowUpCancelRoutes(settings, pgDB)
	addErr("followups.cancel", reg, err)
	reg, err = callCenterFollowUpEditRoutes(settings, pgDB)
	addErr("followups.edit", reg, err)
	reg, err = callCenterDocumentMetadataRoutes(settings, pgDB)
	addErr("documents.metadata", reg, err)
	reg, err = callCenterDocumentUploadRoutes(settings, pgDB)
	addErr("documents.upload", reg, err)
	reg, err = callCenterDocumentDownloadRoutes(settings, pgDB)
	addErr("documents.download", reg, err)
	reg, err = callCenterDocumentPreviewRoutes(settings, pgDB)
	addErr("documents.preview", reg, err)
	reg, err = callCenterDocumentDeleteRoutes(settings, pgDB)
	addErr("documents.delete", reg, err)
	reg, err = callCenterCustomerSearchRoutes(settings, pgDB)
	addErr("customers.search", reg, err)
	reg, err = customerProfileRoutes(settings, pgDB)
	addErr("customers.profile", reg, err)
	reg, err = regionalAdminRoutes(settings, pgDB)
	addErr("regionals", reg, err)
	reg, err = csOfficerStatusRoutes(settings, pgDB)
	addErr("csofficers", reg, err)
	reg, err = userLevelCatalogRoutes(settings, pgDB)
	addErr("userlevels", reg, err)
	reg, err = breadcrumbLinksRoutes(settings, pgDB)
	addErr("breadcrumbs", reg, err)
	reg, err = complaintTypeMasterRoutes(settings, pgDB)
	addErr("masters.complaint_types", reg, err)
	reg, err = complaintSourceMasterRoutes(settings, pgDB)
	addErr("masters.complaint_sources", reg, err)
	reg, err = shippingServiceMasterRoutes(settings, pgDB)
	addErr("masters.shipping_services", reg, err)
	reg, err = documentTypeMasterRoutes(settings, pgDB)
	addErr("masters.document_types", reg, err)
	reg, err = handlingStatusMasterRoutes(settings, pgDB)
	addErr("masters.handling_statuses", reg, err)
	reg, err = officeMasterRoutes(settings, pgDB)
	addErr("masters.offices", reg, err)
	reg, err = followUpStatusMasterRoutes(settings, pgDB)
	addErr("masters.followup_statuses", reg, err)
	reg, err = helpCategoryMasterRoutes(settings, pgDB)
	addErr("masters.help_categories", reg, err)
	reg, err = holidayCalendarMasterRoutes(settings, pgDB)
	addErr("masters.holiday_calendar", reg, err)
	reg, err = timezoneMasterRoutes(settings, pgDB)
	addErr("masters.timezones", reg, err)
	reg, err = languagesMasterRoutes(settings, pgDB)
	addErr("masters.languages", reg, err)
	reg, err = appSettingsRoutes(settings, pgDB)
	addErr("appsettings", reg, err)
	reg, err = helpArticleRoutes(settings, pgDB)
	addErr("help", reg, err)
	reg, err = announcementRoutes(settings, pgDB)
	addErr("announcements", reg, err)
	reg, err = guestIntakeReviewRoutes(settings, pgDB)
	addErr("intake.review", reg, err)
	reg, err = userAdminRoutes(settings, pgDB)
	addErr("users", reg, err)
	reg, err = gagalXrayRoutes(settings, pgDB)
	addErr("gagalxray", reg, err)
	statsReg, _, statsErr := statsRoutes(settings, pgDB)
	addErr("stats", statsReg, statsErr)

	for _, register := range v2Registrars {
		register(apiV2)
	}
	log.Printf("[API v2 PG] Mounted %d module groups under /api/v2 (database=%s)", len(v2Registrars), settings.Postgres.Database)
}

