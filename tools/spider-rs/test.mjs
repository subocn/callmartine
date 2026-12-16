import { Website, pageTitle } from '@spider-rs/spider-rs'

const website = new Website('https://example.com')
  .withBudget({ '*': 5 })
  .build()

await website.crawl((_err, page) => {
  console.log(page.statusCode, page.url, '-', pageTitle(page))
})

console.log('pages:', website.getPages().length, 'links:', website.getLinks().length)
process.exit(0)
